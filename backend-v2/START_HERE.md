# Portfolio Optimizer API v2

把解压后的 backend-v2 文件夹放在现有项目根目录，与 backend 和 .venv 并列。保留原 backend。项目根目录运行

    .venv/bin/python -m uvicorn main:app --app-dir backend-v2 --port 8001 --reload --reload-dir backend-v2

打开 http://127.0.0.1:8001/docs ，展开 POST /analyze，点击 Try it out，保留默认 JSON，点击 Execute。首次运行需要联网下载行情。新的路径含有独立模块，日后修改时请确认编辑的是 backend-v2。按 Control+C 停止。

## 请求与返回

- GET / 检查服务。POST /screen 接收 tickers、start_date、end_date，返回逐股筛选结果和原因。默认筛选至少 12 个完整月、每月 18 个有效交易日和区间日均成交量 5000。
- POST /optimize 保留原版默认请求和百分数单位。可加 max_sector_weight、min_holdings、max_holdings、min_weight、fee_per_trade。默认不收费，不做筛选。启用持仓数量限制时最低权重默认 1%。
- POST /backtest、/benchmark、/risk、/frontier、/analyze 共享同一请求格式，均可发送 {} 使用示范参数。/frontier 仅用训练行情。网页一次请求 /analyze 即可，其他路径适合调试。未定义的统计值以 null 返回。
- 日期左闭右开。输入权重、利率和置信水平为小数。分析接口输出权重与收益率为小数，benchmark.summary 中带 (%) 的列已乘 100。金额为 CAD。backtest.annual_return 是日均收益乘 252，total_return 为含初始费用的区间收益。日收益序列从买入后开始，Sharpe 不含建仓当天手续费。
- backtest.costs.allocation 为初始买入金额，backtest.screening 为筛选结果。benchmark.values 为四条净值曲线，risk.correlation_matrix 为按代码索引的相关矩阵。frontier 为训练期入选持仓的可行前沿，收益区间退化或求解失败时 /analyze 返回空数组及 frontier_warning。
- 默认用 30 个候选、10–20 个持仓、单股 1%–15%、行业上限 40%、本金 100 万、每笔首次买入 9.99。最低权重、手续费与筛选条件为演示参数，未逐项核对课程原始规定。

## 验证与限制

现有环境可直接启动。独立安装时使用 requirements.txt（保留上传的版本清单）。离线测试额外使用 httpx，若当前 Starlette 提示需要 httpx2，请按提示安装。测试命令为

    .venv/bin/python -m pip install httpx
    .venv/bin/python backend-v2/check_api.py

测试脚本只在自己的进程里替换行情源，不会修改网站行为。六组测试覆盖 8 条路径、3 种策略、缺失行情、错误输入、持仓上限、成本、净值和前沿。未验证 Yahoo 实时连接或 Mac 锁定版本组合。

- 同一请求复用筛选和训练价格。数据源可能限流。遇到错误先用 /screen 查看原因。共同交易日可能导致区间缩短，检查 backtest.portfolio_values 首末日期。ETF 缺少组合交易日会报错，未做插值。
- 当前行业标签和预选股票池存在历史偏差。按复权价格模拟碎股持有，不计卖出费用、税、滑点或换汇点差。等权对比只衡量同组股票的分配差异。风险 Beta 使用 VFV.TO，VaR 金额按初始本金折算。
- 最小波动和最大 Sharpe 用单股得分先选股，再在已选集合优化，不能保证全局最优。若单股上限逼近 1/持仓数，前沿可能缩为一点。
- 这是本地开发版，未部署。原始方向来自 CFM 101 小组项目，个人扩展使用独立副本。
