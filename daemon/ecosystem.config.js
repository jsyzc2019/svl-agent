// pm2 托管配置：7x24 常驻 daemon（A5 物理自发 runtime 载体）
// 纪律：本配置不含任何 token/密钥（承 C6 凭据自管）；daemon 只做只读体检不联网。
// 启动：pm2 start daemon/ecosystem.config.js
// 自启：pm2 startup && pm2 save
module.exports = {
  apps: [{
    name: 'perpetual-daemon',
    script: 'life_kernel/perpetual_daemon.py',
    interpreter: 'python3.11',
    cwd: __dirname + '/..',
    // run_forever 由 __main__ 入口驱动：max_ticks=None 无限常驻，interval 5 分钟
    // A7 用户裁定：state_provider 从 default_state 常量切到 chain provider（真实只读取料驱动 tick）。
    // 取料限 allowlist + 凭证边界；无 token/密钥注入（见下方 env: {}）。
    args: '--forever --interval 300 --provider chain',
    instances: 1,
    autorestart: true,          // 崩溃自启：物理常驻的关键机制
    watch: false,
    max_restarts: 100,
    restart_delay: 3000,
    error_file: 'daemon/pm2-error.log',
    out_file: 'daemon/pm2-out.log',
    log_date_format: 'YYYY-MM-DDTHH:mm:ssZ',
    // 不注入任何凭据到环境；出域取料须另行授权并按 proxy+vault 边界注入
    env: {}
  }]
};
