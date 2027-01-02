"""Shared prompt, document budgeting, and length checks for CoT SFT generation."""

MAX_DOCUMENT_TOKENS = 4096
MAX_TRAINING_TOKENS = 1024
DOC_SEPARATORS = ("<doc_seperator>", "<doc_separator>", "<|doc_separator|>")

SYSTEM_PROMPT = "You are a helpful assistant."
ANSWER_PROMPT = """I am going to give you some additional information that might help you answer a question.

Additional Information:
{documents}

INSTRUCTION: First understand what the question is asking, then, step by step, go and retrieve any information that might be helpful. Finally, put all the information together to answer the question below.

Use the additional information above to answer the question. In your thinking, refer to the content as 'the additional information' — never as 'Document 1', 'Document 2', 'the user said', or any numbered/labeled reference.

Keep the final answer concise.

QUESTION: {question}"""


def token_length(tokenizer, text: str) -> int:
    return len(tokenizer(text, add_special_tokens=False, truncation=False)["input_ids"])


def split_documents(value) -> list[str]:
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    text = str(value or "")
    for separator in DOC_SEPARATORS[1:]:
        text = text.replace(separator, DOC_SEPARATORS[0])
    return [part.strip() for part in text.split(DOC_SEPARATORS[0]) if part.strip()]


def build_document_block(
    tokenizer, positive_documents, negative_documents=(), max_tokens=MAX_DOCUMENT_TOKENS
):
    """Greedily add whole positives then negatives, always preserving positive-first order.

    The first positive is truncated only when it alone exceeds the budget. Once a later
    document does not fit, iteration stops; later documents are not searched for a smaller fit.
    """
    positives = split_documents(positive_documents)
    negatives = split_documents(negative_documents)
    if not positives:
        return "", 0, 0, False

    first = positives[0]
    first_truncated = False
    if token_length(tokenizer, first) > max_tokens:
        ids = tokenizer(first, add_special_tokens=False, truncation=True, max_length=max_tokens)["input_ids"]
        first = tokenizer.decode(ids, skip_special_tokens=True)
        while token_length(tokenizer, first) > max_tokens:
            ids = ids[:-1]
            first = tokenizer.decode(ids, skip_special_tokens=True)
        first_truncated = True

    block = first
    included_positives = 1
    included_negatives = 0
    ordered_documents = [(doc, True) for doc in positives[1:]]
    ordered_documents.extend((doc, False) for doc in negatives)
    for document, is_positive in ordered_documents:
        candidate = block + "\n\n" + document
        if token_length(tokenizer, candidate) > max_tokens:
            break
        block = candidate
        if is_positive:
            included_positives += 1
        else:
            included_negatives += 1
    return block, included_positives, included_negatives, first_truncated


def training_sequence_length(tokenizer, question: str, think: str, answer: str) -> int:
    prefix = tokenizer.apply_chat_template(
        [{"role": "user", "content": question}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=True,
    )
    target = f"<think>\n\n{think}</think>\n\n{answer}"
    return token_length(tokenizer, prefix + target + (tokenizer.eos_token or "<|im_end|>"))
