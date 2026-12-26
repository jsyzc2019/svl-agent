import { dshFreezeSurfaceValue } from '@deepseek-ai/cordis'
import { checkDshRequestRoute, planDshRequestProjection, planDshRequestHeader, planDshRuntimeMessages } from '@deepseek-ai/cordis'
import { dshCanCloseFailedTurn, dshContinueTurn, dshNextRecordedTurn, dshReplaceTurnOutcome, verifyRepairResults } from '@deepseek-ai/cordis'
import { beginDshDriver, cancelDshDriver, claimDshIdleWake, clearDshIdleWake, currentDshDriver, deferDshSubscriberWake, dshDriverCancellation, dshIdleBarrier, dshInboxBoundary, finishDshMaintenance, flushDshNativeSession, invokeDshSubscriber, latchDshIdleWake, requireDshParallelCap, routeDshInbox, type Activity } from '@deepseek-ai/cordis'
import { cancelChildEpochs, durableModel, prepareDurableEffects } from '@deepseek-ai/cordis'
/**
 * Default Agent driver over queued turns and step-boundary input. Every request
 * is derived from the session log.
 * @module dsh-agent-loop/agent
 */

import type {
  Agent,
  AgentCancelCause,
  AgentEventDispatch,
  AgentOptions,
  AgentStatus,
  CancelOptions,
  ModelSelection,
  ModelSelectionProjectionState,
  InboxTarget,
  PreStepDecision,
  RequestErrorAction,
} from '@deepseek-ai/dsh-agent'
import { AgentModel, agentEvents, assembleContextFor } from '@deepseek-ai/dsh-agent'
import type { GenerateOptions, LlmCallConfig, Message, PreparedLlmCall } from '@deepseek-ai/dsh-llm'
import {
  LlmError,
  createAssistantMessage,
  createDeveloperMessage,
  errorChain,
  markAgentLoopRequest,
} from '@deepseek-ai/dsh-llm'
import { assertNever, deepFreeze } from '@deepseek-ai/dsh-util-values'
import type { Scope } from '@deepseek-ai/dsh-scope'
import { createScope } from '@deepseek-ai/dsh-scope'
import type { EpochHeader, RequestContext, Session, SessionId, SessionEvent, SessionSeq, TurnEndReason, UserMessage } from '@deepseek-ai/dsh-session'
import { ToolCallRecovery } from '@deepseek-ai/dsh-session'
import { canonicalHeader, headerEquals } from '@deepseek-ai/dsh-session-store'
import { renderContextSections } from '@deepseek-ai/dsh-system-prompt'
import type { PromptAssembly } from '@deepseek-ai/dsh-system-prompt'
import { ToolBatchExecutionError } from '@deepseek-ai/dsh-tools'
import { ToolStep } from '@deepseek-ai/dsh-tools/pipeline'
import { Context } from '@deepseek-ai/cordis'
import { ReactLoopInbox, type InboxProjectionState } from './inbox.ts'
import { RuntimeContextProjection } from './runtime-context.ts'
import { AssistantStreamAttempt } from './assistant-stream.ts'

/** Projected facts consumed by this driver; registration stays with the factory. */
interface LoopProjections {
  /** Current model selection, including pending changes. */
  readonly modelSelection: () => ModelSelectionProjectionState
  /** Current queued and claimed input. */
  readonly inbox: () => InboxProjectionState
}

type Phase =
  | { kind: 'idle'; lastTurn: number }
  | {
    kind: 'maintenance'
    abort: AbortController
    lastTurn: number
  }
  | { kind: 'running'; abort: AbortController; turn: number; step: number }

type StepEndReason = Extract<TurnEndReason, { kind: 'completed' | 'max-tokens' }>

type PreparedStep =
  | { kind: 'reject' }
  | {
    kind: 'enter'
    messages: UserMessage[]
    startsRequestSeries?: true
    assembly: PromptAssembly
    selection: Readonly<ModelSelection>
    /** Entries the step declared; its tool batch and program calls execute only these. */
    toolStep: ToolStep
  }

/** Remove adapter-derived values before plugins propose the next request config. */
function requestProposal(header: EpochHeader): LlmCallConfig {
  if (header.adapterDefaults === undefined) return header.config
  const proposal = { ...header.config }
  if (header.adapterDefaults.reasoningEffort === true) delete proposal.reasoningEffort
  if (header.adapterDefaults.maxTokens === true) delete proposal.maxTokens
  return proposal
}

/**
 * Read the cause `cancel()` passed when aborting a loop-owned signal, copying
 * only the fields `turn/end` records. The live reason stays the caller's
 * object, and Node's fetch assigns a `stack` onto it that `Session.append`
 * would either log or reject as data JSON cannot hold.
 * @param signal - a turn or maintenance signal this loop owns.
 * @returns the copied cause, or undefined while the signal is still live.
 */
function abortedCancelCause(signal: AbortSignal): AgentCancelCause | undefined {
  if (!signal.aborted) return undefined
  // `cancel()` is the only aborter of the signals this loop owns.
  const cause = signal.reason as AgentCancelCause
  switch (cause.kind) {
    case 'user':
    case 'parent':
    case 'disposed':
      return { kind: cause.kind }
    case 'hook':
      return { kind: 'hook', reason: cause.reason }
    /* v8 ignore next -- cancel accepts the closed AgentCancelCause union */
    default:
      return assertNever(cause)
  }
}

/** Drives one session through turn and step boundaries. */
export class ReactLoopAgent implements Agent {
  readonly model: AgentModel
  readonly inbox: ReactLoopInbox
  private phase: Phase
  private activityDone: Promise<void> = Promise.resolve()
  private verifiedCheckpoint: (() => Promise<void>) | undefined
  private verifiedFailedEnd: { turn: number; start: SessionSeq } | undefined

  /** The agent-scoped registration boundary; the lifecycle owner unwinds it after the driver exits. */
  readonly scope: Scope
  readonly ctx: Context

  /** Fused dispatcher, built once in the constructor so hot-path dispatches never allocate. */
  private readonly dispatch: AgentEventDispatch

  /** Whether this loop instance has appended its initial/resume request anchor. */
  private requestHeaderLogged = false
  /** Surface generation at attachment or the preceding built request. */
  private requestSurfaceGeneration: number
  private readonly runtimeContext: RuntimeContextProjection
  /** Process-local revision of assistant frames for this attached Session. */
  private assistantStreamRevision = 0
  private assistantAttemptCounter = 0
  /** Identities fully frozen by this loop; weak references do not retain replaced history. */
  private readonly frozenMessages = new WeakSet<Message>()

  constructor(
    private loopCtx: Context,
    public readonly id: SessionId,
    public readonly options: AgentOptions,
    public readonly session: Session,
    projections: LoopProjections,
    lastTurn: number,
    private readonly lifetimeSignal: AbortSignal,
  ) {
    this.requestSurfaceGeneration = session.surface.contentGeneration
    this.dispatch = agentEvents(loopCtx, this)
    this.scope = createScope(loopCtx, this)
    this.ctx = this.scope.ctx
    this.model = new AgentModel(projections.modelSelection, session, options)
    this.inbox = new ReactLoopInbox(projections.inbox, session, this.dispatch)
    this.phase = { kind: 'idle', lastTurn }
    this.runtimeContext = new RuntimeContextProjection(this.ctx, session)
  }

  // Discovery reports model activity. The lane and whenIdle still own
  // the final native write even after the last step has returned.
  get executingTurn(): boolean {
    return this.status === 'running' && !this.verifiedCheckpoint
  }

  get status(): AgentStatus {
    return this.phase.kind === 'idle' || this.phase.kind === 'maintenance' ? 'idle' : 'running'
  }

  /** Commit a phase and publish its externally visible status transition. */
  private setPhase(next: Phase): void {
    const previousStatus = this.status
    this.phase = next
    const status = this.status
    if (status !== previousStatus) {
      this.dispatch.emit('agent/status', { status })
    }
  }

  send(message: UserMessage, target: InboxTarget, wakeup: boolean): void {
    // Waking input cannot join an aborted activity, so it starts the next turn.
    // Captured before the insertion so a reentrant cancel from a splice observer cannot reclassify it.
    const route = this.inbox.submit(message, () =>
      routeDshInbox(target, wakeup, this.phase.kind !== 'idle' && this.phase.abort.signal.aborted))
    if (route.wake) this.wakeDriver(route.afterAbort, route.occurrence)
  }

  followup(input: UserMessage): void {
    this.send(input, 'next-turn', true)
  }

  steer(input: UserMessage): void {
    this.send(input, 'next-step', true)
  }

  inject(input: UserMessage): void {
    this.send(input, 'next-step', false)
  }

  cancel(cause: AgentCancelCause, options: CancelOptions = {}): void {
    const owner = currentDshDriver(this)
    if (owner) this.inbox.clearWakes(owner)
    clearDshIdleWake(this)
    cancelChildEpochs(this.session)
    try {
      if (!options.keepInbox) this.inbox.clear()
    } finally {
      // Queue persistence must not prevent cancellation of admitted work.
      if (this.phase.kind !== 'idle') {
        if (!options.keepInbox) clearDshIdleWake(this)
        const abort = this.phase.abort
        try { cancelDshDriver(this, cause) } finally { abort.abort(cause) }
      }
    }
  }

  runMaintenance<T>(job: (signal: AbortSignal) => Promise<T>): Promise<T> {
    if (this.phase.kind !== 'idle') throw new Error(`agent "${this.id}" already has active work`)
    const done = Promise.withResolvers<void>()
    const maintenance: Phase = {
      kind: 'maintenance',
      abort: new AbortController(),
      lastTurn: this.phase.lastTurn,
    }
    const activity = beginDshDriver(this.session,this)
    this.setPhase(maintenance)
    this.activityDone = done.promise
    return (async () => {
      try {
        return await job(maintenance.abort.signal)
      } finally {
        finishDshMaintenance(activity)
        this.setPhase({ kind: 'idle', lastTurn: maintenance.lastTurn })
        const cause = abortedCancelCause(maintenance.abort.signal)
        if (claimDshIdleWake(activity,this.inbox.hasDeferredWake(activity),cause?.kind === 'disposed')) this.wakeDriver()
        done.resolve()
      }
    })()
  }

  /**
   * Start one driver, or latch its wake behind maintenance or an aborted
   * activity. A wake sent while idle always opens its turn boundary, even
   * when its message was cleared; only a latched replay is suppressed when
   * the queue no longer holds the wake.
   * @param wakeAfterAbort - the {@link send} classification, captured before
   *   the inbox insertion so a reentrant cancel cannot reclassify it.
   */
  private wakeDriver(wakeAfterAbort = false, occurrence?: UserMessage): void {
    if (this.lifetimeSignal.aborted) return
    if (this.verifiedCheckpoint && this.phase.kind === 'running') {
      const owner = latchDshIdleWake(this,abortedCancelCause(this.phase.abort.signal)?.kind === 'disposed' ? 3 : 2)
      if (owner && occurrence) this.inbox.bindWake(occurrence, owner)
      if (deferDshSubscriberWake(this)) return
      this.activityDone = this.verifiedCheckpoint()
      void this.activityDone.catch((error: unknown) => this.ctx.logger.error(error))
      return
    }
    if (this.phase.kind !== 'idle') {
      // Maintenance and aborted drivers cannot deliver the wake: latch it for
      // replay at convergence. Live drivers claim queued work themselves;
      // disposal never latches, so teardown waits on no model turn.
      const reason = abortedCancelCause(this.phase.abort.signal)
      // Capture the wake on the current owner even if an inbox observer
      // cancels synchronously. The idle boundary consumes this receipt once.
      const owner = latchDshIdleWake(this,reason?.kind === 'disposed' ? 3 : this.phase.kind === 'maintenance' ? 2 : wakeAfterAbort ? 1 : 0)
      if (owner && occurrence) this.inbox.bindWake(occurrence, owner)
      return
    }
    // A run joins its native writer without rerunning lifecycle listeners
    // reserved for continuation settlement and explicit session/flush.
    const flush = () => flushDshNativeSession(this.session)
    const activity = beginDshDriver(this.session,this)
    const driver = Promise.withResolvers<void>()
    this.activityDone = driver.promise
    this.setPhase({
      kind: 'running',
      abort: new AbortController(),
      turn: this.phase.lastTurn,
      step: 0,
    })
    this.loopCtx.agents.withInitiator(this, () => this.kick(activity, flush)).then(driver.resolve, driver.reject)
  }

  async whenIdle(): Promise<void> {
    // An awaited lifecycle hook cannot join its own completion.
    if (deferDshSubscriberWake(this)) return
    if (this.verifiedCheckpoint) this.activityDone = this.verifiedCheckpoint()
    let activity: Promise<void>
    do {
      await (activity = this.activityDone)
    } while (activity !== this.activityDone)
  }

  /** Report one failure at its live boundary, then preserve it for driver containment. */
  private throwError(error: unknown): never {
    const turn = this.phase.kind === 'running' ? this.phase.turn : this.phase.lastTurn
    const step = this.phase.kind === 'running' ? this.phase.step : 0
    this.dispatch.emit('agent/error', { turn, step, error })
    throw error
  }

  private async kick(activity: Activity, flush: () => Promise<void>): Promise<void> {
    try {
      while (await this.turn(activity)) {}
      // Sends that saw a live driver still own their exact pending wakes at a clean exit.
      if (this.inbox.hasDeferredWake(activity)) activity.latchIdleWake(2)
    } catch (_error) {
      // Reported failures and cancellation are contained at the driver boundary.
    } finally {
      this.verifiedCheckpoint = dshIdleBarrier(activity, flush, () => {
        this.verifiedCheckpoint = undefined
        if (this.phase.kind === 'running') {
          const { turn, abort } = this.phase
          this.setPhase({ kind: 'idle', lastTurn: turn })
          const woke = claimDshIdleWake(activity,this.inbox.hasDeferredWake(activity),abortedCancelCause(abort.signal)?.kind === 'disposed')
          this.inbox.clearWakes(activity)
          if (woke) this.wakeDriver()
        }
      })
      await this.verifiedCheckpoint()
    }
  }

  private async preStep(target: InboxTarget, position: { turn: number; step: number }, activity: Activity): Promise<PreparedStep> {
    /* v8 ignore next -- private callers establish the running phase before proposing a step */
    if (this.phase.kind !== 'running') throw new Error(`agent "${this.id}": pre-step outside running phase`)
    const signal = this.phase.abort.signal
    const claim = this.inbox.prepareClaim(target, position.turn)
    try {
      const claimed = claim.messages
      const selection = this.model.current()
      if (selection === undefined) {
        throw new Error(`agent "${this.id}" has no provider/model: set AgentOptions.provider and AgentOptions.model or record a model selection`)
      }
      const toolStep = ToolStep.capture(this.loopCtx.tools, this)
      const assembly = await this.loopCtx.systemPrompt.assemble({
        ...assembleContextFor(this, signal), modelSelection: selection, toolStep,
      })
      signal.throwIfAborted()
      activity.authorizeTurnInput(position.turn)
      const decision = await this.dispatch.waterfall(
        'agent/pre-step', { messages: claimed, ...position, signal, modelSelection: selection },
        (): Promise<PreStepDecision> => {
          const sections = renderContextSections(assembly)
          const context = this.runtimeContext.project(sections)
          return Promise.resolve<PreStepDecision>({
            kind: 'enter',
            messages: context === undefined ? claimed : [...claimed, context],
          })
        },
      )
      signal.throwIfAborted()
      if (decision.kind === 'reject') return decision
      activity.authorizeTurnInput(position.turn)
      claim.accept()
      return { ...decision, assembly, selection, toolStep }
    } finally { claim.close() }
  }
  private toolsChanged(tools: PromptAssembly['tools']): boolean {
    const baseline = this.session.requestHeader()
    if (baseline === undefined) return false
    return !headerEquals(baseline, canonicalHeader({ ...baseline, tools: [...tools] }))
  }

  /** Open one turn before claiming its first proposed step. */
  private async turn(activity: Activity): Promise<boolean> {
    if (this.phase.kind !== 'running') {
      this.throwError(new Error(`agent "${this.id}": turn without driver reservation`))
    }
    const phase = this.phase
    const { signal } = phase.abort
    signal.throwIfAborted()
    // External journal writers can have advanced the session between turns.
    const boundary = this.loopCtx.agents.turnBoundaryOf(this.session)
    if (boundary.openTurnStartSeq !== null) {
      const failed = this.verifiedFailedEnd
      const step = boundary.lastStepBoundary
      const openStep = step?.kind === 'start' && step.seq > boundary.openTurnStartSeq
      // A retry can close its own failed terminal write. An unrelated open
      // tail or a step missing settlements still requires trajectory recovery.
      if (!failed || !dshCanCloseFailedTurn(failed.start, boundary.openTurnStartSeq,
        failed.turn, boundary.lastTurn, openStep)) {
        this.throwError(new Error('The previous DSH turn requires trajectory recovery'))
      }
      try {
        activity.authorizeBinding()
        this.session.append('turn/end', { turn: failed.turn, reason: { kind: 'interrupted' } })
        activity.append()
      } catch (error: unknown) {
        this.throwError(error)
      }
    }
    this.verifiedFailedEnd = undefined
    const turn = dshNextRecordedTurn(phase.turn, boundary.lastTurn)
    let started: SessionSeq
    try {
      // Status listeners can retire this generation before the first append.
      activity.authorizeBinding()
      started = this.session.append('turn/start', { turn }).seq
      activity.commitTurn(turn)
    } catch (error: unknown) {
      this.throwError(error)
    }
    phase.turn = turn
    let turnEnds: TurnEndReason | null = null
    let repairRejected = false
    let target: InboxTarget = 'next-turn'
    try {
      while (true) {
        signal.throwIfAborted()
        const step = phase.step + 1
        // Inbox input belongs to the turn only after start commits.
        activity.authorizeTurnInput(turn)
        const decision = await this.preStep(target, { turn, step }, activity)
        activity.authorizeTurnInput(turn)
        const proposed = dshInboxBoundary(0, decision.kind === 'enter', turnEnds !== null,
          phase.step === 0, decision.kind === 'enter' ? decision.messages.length : 0)
        if (decision.kind === 'reject') {
          if (proposed !== 'blocked') throw new Error('Invalid rejected-step receipt')
          this.inbox.clearWakes(activity)
          turnEnds = { kind: 'blocked' }
          return false
        }
        if (proposed === 'stop') break
        // A removed waking message or an enter decision rewritten to empty
        // still owns the initial turn boundary, but it spends no model call.
        if (proposed === 'empty') {
          turnEnds = { kind: 'completed' }
          return false
        }
        signal.throwIfAborted()
        if (proposed !== 'start') throw new Error('Invalid admitted-step receipt')
        activity.authorizeTurnInput(turn)
        this.session.append('step/start', { turn, step })
        phase.step = step
        const toolRecovery = new ToolCallRecovery()
        const toolEvents: SessionEvent[] = []
        const stopRecovery = this.ctx.on('session/event', (session, event) => {
          if (session !== this.session) return
          toolRecovery.observe(event)
          if (event.type === 'assistant/message' || event.type === 'tool/result') toolEvents.push(event)
        })
        try {
          // max-tokens is sticky: once any step hits the ceiling, later steps
          // that complete normally must not downgrade the turn outcome.
          const stepEnd = await this.step(decision, activity)
          // max-tokens stays sticky: a later completed step must not
          // downgrade the turn outcome.
          if (dshReplaceTurnOutcome(turnEnds !== null, turnEnds?.kind === 'max-tokens')) turnEnds = stepEnd
        } catch (error: unknown) {
          try {
            repairRejected = true
            const results = verifyRepairResults(toolEvents, toolRecovery.results())
            repairRejected = false
            for (const event of results) {
              this.session.append('tool/result', event.data, {
                surfaceOp: 'append',
                ...event.sourceEventSeqs === undefined ? {} : { sourceEventSeqs: event.sourceEventSeqs },
              })
            }
          } catch (recoveryError: unknown) {
            throw new AggregateError([error, recoveryError], 'Step failed and its pending tool results could not be recorded', { cause: error })
          }
          throw error
        } finally {
          stopRecovery()
          if (!repairRejected) this.session.append('step/end', { turn, step })
        }
        signal.throwIfAborted()
        if (turnEnds !== null) {
          if (dshInboxBoundary(1, true, true, false, this.inbox.nextStep.length) === 'notify') {
            // Only this awaited lifecycle hook holds the run. Notifications remain detached.
            await invokeDshSubscriber(this, () => this.dispatch.serial('agent/turn-stopping', { turn, signal }))
            signal.throwIfAborted()
            activity.authorizeTurnInput(turn)
          }
          // A stopping hook may add steering before the same turn settles.
          if (dshInboxBoundary(2, true, true, false, this.inbox.nextStep.length) === 'stop') break
        }
        target = 'next-step'
      }
    } catch (error: unknown) {
      // A cause is present exactly while the signal is aborted.
      const cause = dshDriverCancellation(this) ?? abortedCancelCause(signal)
      // Every failure is structured: an `LlmError` keeps its facts, and
      // anything else flattens to `errorChain` text under the `UNKNOWN` code.
      turnEnds = cause === undefined
        ? {
          kind: 'error',
          error: error instanceof LlmError
            ? error.failure
            : { message: errorChain(error), code: 'UNKNOWN' },
        }
        : { kind: 'aborted', reason: cause }
      // Before `turn/end` settles the claim, the inbox returns it unless the queue was cleared.
      try {
        this.inbox.returnClaims()
      } catch (returnError: unknown) {
        // kick() contains only reported failures; the original error is in `turn/end`.
        this.throwError(returnError)
      }
      if (cause !== undefined) throw error
      this.throwError(error)
    } finally {
      try {
        // Every non-rejected exit must supply a terminal reason.
        if (!repairRejected) {
          if (turnEnds === null) throw new Error('Missing turn outcome')
          this.session.append('turn/end', { turn, reason: turnEnds })
          activity.append()
        }
      } catch (error: unknown) {
        this.verifiedFailedEnd = { turn, start: started }
        this.throwError(error)
      }
    }
    if (!dshContinueTurn(this.inbox.hasPending, signal.aborted)) return false
    phase.abort = new AbortController()
    // A fresh controller makes a latch set on the old one stale: the live driver claims the queue itself.
    activity.clearIdleWake()
    phase.step = 0
    return true
  }

  private async step(decision: Extract<PreparedStep, { kind: 'enter' }>, activity: Activity): Promise<StepEndReason | null> {
    /* v8 ignore next -- private callers establish the running phase before executing a step */
    if (this.phase.kind !== 'running') throw new Error(`agent "${this.id}": step outside running phase`)
    const { turn, step, abort: { signal } } = this.phase
    signal.throwIfAborted()

    const { assembly } = decision
    let firstAttempt = true
    while (true) {
      const { config, preparedCall } = await this.prepareRequest(turn, step, decision.selection, signal)
      const currentContext = this.loopCtx.systemPrompt.refreshContext(assembly, {
        ...assembleContextFor(this, signal), modelSelection: decision.selection,
      })
      const sections = renderContextSections(currentContext)
      const context = this.runtimeContext.project(sections)
      signal.throwIfAborted()
      // Join the writer before publishing messages. A user-message listener
      // can start a title request, so preserve the native order from publication to dispatch.
      const preparedStorage = prepareDurableEffects(this.session)
      if (preparedStorage) {
        await preparedStorage
        signal.throwIfAborted()
      }
      // Request preparation may suspend. Revalidate the turn before
      // publishing the user and system entries it owns.
      activity.authorizeTurnInput(turn)
      // The prepared adapter owns system placement for this exact attempt.
      // Compare with the attachment baseline even before its first request.
      const projection = planDshRequestProjection(
        this.requestSurfaceGeneration, this.session.surface.contentGeneration,
        firstAttempt, decision.startsRequestSeries === true,
        this.toolsChanged(assembly.tools),
        preparedCall?.systemPromptUpdate === 'in-history',
        preparedCall?.toolUpdate !== undefined,
      )
      const { startsRequestSeries } = projection
      for (const { message, intent } of assembly.systemUpdates(!firstAttempt)) {
        this.session.append('system/message', { turn, step, message }, intent)
      }
      // Replace runtime markers with the refresh that completed after
      // request preparation. Only the first attempt forwards ordinary input.
      for (const message of planDshRuntimeMessages(decision.messages, firstAttempt, context)) {
        this.session.append('user/message', message, { surfaceOp: 'append' })
      }
      firstAttempt = false
      const request = this.buildRequest(config, preparedCall, assembly.tools, { turn, step }, startsRequestSeries, signal)
      const live = new AssistantStreamAttempt(
        this.session.id,
        ++this.assistantAttemptCounter,
        () => ++this.assistantStreamRevision,
        turn,
        step,
        (frame) => { this.dispatch.emit('agent/assistant-stream', { frame }) },
        this,
      )
      const settleDurable = durableModel(this.ctx[Context.root].fiber._disposables,this.session)
      try {
        const stream = preparedCall?.stream(request) ?? this.loopCtx.llm.stream(request)
        signal.throwIfAborted()
        live.start()
        for await (const chunk of stream) {
          signal.throwIfAborted()
          live.push(chunk)
        }
        signal.throwIfAborted()
        live.seal()
      } catch (error: unknown) {
        if (!live.started) throw error
        live.seal(signal.aborted ? 'aborted' : 'error')
        try {
          if (signal.aborted) {
            const content = live.interruptedBlocks()
            if (content.length > 0) {
              live.settle('assistant/message', () => this.session.append('assistant/message', {
                turn,
                step,
                message: createAssistantMessage({
                  content,
                  source: {
                    provider: request.provider,
                    model: request.model,
                    ...live.replayState === undefined ? {} : { replayState: live.replayState },
                  },
                }),
                interrupted: true,
                ...live.usage === undefined ? {} : { usage: live.usage },
                stream: live.stream,
              }, { surfaceOp: 'append' }).seq)
            } else {
              live.settle(
                'assistant/attempt',
                () => this.session.append('assistant/attempt', { turn, step, stream: live.stream }).seq,
              )
            }
          } else {
            live.settle(
              'assistant/attempt',
              () => this.session.append('assistant/attempt', { turn, step, stream: live.stream }).seq,
            )
          }
        } catch (settlementError: unknown) {
          throw new AggregateError(
            [error, settlementError],
            'Assistant stream failed and its durable settlement was rejected',
            { cause: error },
          )
        }
        throw error
      } finally {settleDurable?.(live.usage)}
      try {
        const finish = live.finish
        if (finish.kind === 'error' || finish.kind === 'aborted') {
          live.settle(
            'assistant/attempt',
            () => this.session.append('assistant/attempt', { turn, step, stream: live.stream }).seq,
          )
          activity.retry()
          try {
            const action = await this.dispatch.waterfall(
              'agent/request-error', {
                turn,
                step,
                provider: request.provider,
                failure: finish.failure,
                retryPolicy: preparedCall?.retryPolicy,
                signal,
              },
              () => Promise.resolve<RequestErrorAction>(undefined),
            )
            signal.throwIfAborted()
            if (action?.kind !== 'retry') {
              throw LlmError.fromFailure(finish.failure)
            }
            activity.resume()
          } catch (error) {
            activity.refuseRetry()
            throw error
          }
          continue
        }

        const message = createAssistantMessage({
          content: live.blocks(),
          source: {
            provider: request.provider,
            model: request.model,
            ...live.replayState !== undefined ? { replayState: live.replayState } : {},
          },
        })
        // Reject a bad scheduling snapshot before the message exposes tool calls.
        const toolCalls = message.content.filter(block => block.type === 'tool-call')
        const maxParallelToolCalls = finish.kind !== 'max-tokens' && toolCalls.length > 0
          ? requireDshParallelCap(this.loopCtx.agentLoop.config.maxParallelToolCalls.get())
          : undefined
        live.settle(
          'assistant/message',
          () => this.session.append('assistant/message', {
            turn,
            step,
            message,
            ...live.usage === undefined ? {} : { usage: live.usage },
            stream: live.stream,
          }, { surfaceOp: 'append' }).seq,
        )
        if (finish.kind === 'max-tokens') return { kind: 'max-tokens' }

        if (maxParallelToolCalls === undefined) return { kind: 'completed' }
        try {
          const result = await this.loopCtx.tools.execute({
            calls: toolCalls, signal, agent: this, log: { turn, step },
            maxParallelToolCalls, toolStep: decision.toolStep,
          })
          for (const context of result.additionalContexts) {
            this.inbox.splice('next-step', this.inbox.nextStep.length, 0, [context])
          }
          return result.concluded ? { kind: 'completed' } : null
        } catch (error: unknown) {
          if (!(error instanceof ToolBatchExecutionError)) throw error
          for (const context of error.partial.additionalContexts) {
            this.inbox.splice('next-step', this.inbox.nextStep.length, 0, [context])
          }
          throw error.cause
        }
      } catch (error: unknown) {
        live.abandon()
        throw error
      }
    }
  }

  /** Resolve request config for the step's selection and bind its adapter before admitting model-visible input. */
  private async prepareRequest(
    turn: number,
    step: number,
    selection: Readonly<ModelSelection>,
    signal: AbortSignal,
  ): Promise<{ config: LlmCallConfig; preparedCall?: PreparedLlmCall }> {
    const { session } = this

    // A loop instance seeds output controls from its options until it logs its
    // own header; later steps re-resolve marked defaults.
    const maxTokens = this.options.maxTokens
    const persisted: Partial<LlmCallConfig> = this.requestHeaderLogged
      // oxlint-disable-next-line typescript/no-non-null-assertion -- the instance logged the header it now folds
      ? requestProposal(session.requestHeader()!)
      : maxTokens === undefined ? {} : { maxTokens }
    const { provider: _provider, model: _model, reasoningEffort: _effort, ...controls } = persisted
    const seedConfig = deepFreeze(structuredClone({ ...controls, ...selection }))
    const proposedConfig = await this.dispatch.waterfall(
      'agent/request', { turn, step, signal },
      () => Promise.resolve(seedConfig),
    )
    signal.throwIfAborted()
    const route = checkDshRequestRoute(proposedConfig.provider === selection.provider,
      proposedConfig.model === selection.model, proposedConfig.reasoningEffort === selection.reasoningEffort)
    if (route === 1) {
      throw new Error(`agent "${this.id}": agent/request proposed "${proposedConfig.provider}/${proposedConfig.model}" after step preparation fixed "${selection.provider}/${selection.model}"; use agent.model.select() before step preparation`)
    }
    if (route === 2) {
      throw new Error(`agent "${this.id}": agent/request proposed reasoning effort "${proposedConfig.reasoningEffort ?? 'adapter default'}" after step preparation fixed "${selection.reasoningEffort ?? 'adapter default'}"; use agent.model.select() before step preparation`)
    }
    let config: LlmCallConfig
    let preparedCall: PreparedLlmCall | undefined
    try {
      preparedCall = await this.loopCtx.llm.prepareCall(proposedConfig, signal)
      config = preparedCall.config
    } catch (error: unknown) {
      // Middleware may serve an unregistered route; terminal dispatch still requires an adapter.
      if (!(error instanceof LlmError) || error.code !== 'NO_ADAPTER') throw error
      config = proposedConfig
    }
    signal.throwIfAborted()
    return { config, ...preparedCall === undefined ? {} : { preparedCall } }
  }

  /** Log the resolved envelope and derive a frozen request from the admitted surface. */
  private buildRequest(
    config: LlmCallConfig,
    preparedCall: PreparedLlmCall | undefined,
    tools: GenerateOptions['tools'] & object,
    position: { turn: number; step: number },
    startsRequestSeries: boolean,
    signal: AbortSignal,
  ): GenerateOptions {
    const { session } = this
    const surfaceGeneration = session.surface.contentGeneration
    const header = canonicalHeader({
      config,
      ...preparedCall === undefined ? {} : { adapterDefaults: preparedCall.adapterDefaults },
      ...tools.length > 0 ? { tools } : {},
    })
    const baseline = this.session.requestHeader()
    const { reason, startsSeries } = planDshRequestHeader(
      this.requestSurfaceGeneration, surfaceGeneration, this.requestHeaderLogged,
      baseline !== undefined,
      this.requestHeaderLogged && baseline !== undefined && !headerEquals(baseline, header),
      startsRequestSeries,
    )
    let headerSeq: SessionSeq | undefined
    if (reason !== undefined) {
      const publication = this.session.append('request/header', {
        header, reason, ...startsSeries ? { startsSeries: true } : {},
      })
      if (reason !== 'series') headerSeq = publication.seq
      this.requestHeaderLogged = true
    }
    if (baseline !== undefined && headerSeq !== undefined) {
      const previousNames = new Set(baseline.tools?.map(tool => tool.name))
      const currentNames = new Set(tools.map(tool => tool.name))
      const additions = tools.filter(tool => !previousNames.has(tool.name))
        .map(tool => ({ type: 'tool-addition' as const, toolName: tool.name }))
      const removals = (baseline.tools ?? []).filter(tool => !currentNames.has(tool.name))
        .map(tool => ({ type: 'tool-removal' as const, toolName: tool.name }))
      if (additions.length > 0 || removals.length > 0) {
        session.append('developer/message', {
          ...position,
          message: createDeveloperMessage({ source: { kind: 'tool-registry' }, content: [...additions, ...removals] }),
          ...additions.length > 0 ? { headerSeq } : {},
        }, { surfaceOp: 'append' })
      }
    }
    this.requestSurfaceGeneration = surfaceGeneration

    const contextWindow = preparedCall?.context?.contextWindow
    const systemPromptUpdate = preparedCall?.systemPromptUpdate
    const requestContext: RequestContext = {
      provider: config.provider,
      model: config.model,
      ...contextWindow === undefined ? {} : { contextWindow },
      ...systemPromptUpdate === undefined ? {} : { systemPromptUpdate },
    }
    const previousContext = session.requestContext()
    if (previousContext?.provider !== requestContext.provider
      || previousContext.model !== requestContext.model
      || previousContext.contextWindow !== requestContext.contextWindow
      || previousContext.systemPromptUpdate !== requestContext.systemPromptUpdate) {
      session.append('request/context', requestContext)
    }
    signal.throwIfAborted()

    // canonicalHeader is shallow; append logs a detached snapshot, not these local values.
    deepFreeze(header)
    // A request owns its array. Its already frozen event payloads can
    // remain shared with prior projections and the underlying trajectory.
    const boundaryMessages = dshFreezeSurfaceValue(session.deriveMessages(), false, false, (rows) => {
      for (const message of rows) {
        if (this.frozenMessages.has(message)) continue
        deepFreeze(message)
        this.frozenMessages.add(message)
      }
      Object.freeze(rows)
    }, rows => rows.slice())
    const request = markAgentLoopRequest(Object.freeze({
      ...header.config,
      messages: boundaryMessages,
      toolHistory: session.toolHistory(),
      ...header.tools !== undefined ? { tools: header.tools } : {},
      sessionId: this.session.id,
      signal,
    }))
    return request
  }
}
