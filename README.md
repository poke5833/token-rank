# Token比价榜

AI 大模型 API 中转站真实比价排行榜：每日自动探测 547 家中转站的公开价格、在线状态与延迟，公开打分排名。
纯静态站（单文件 `index.html` + `data/latest.json`），部署在 GitHub Pages，零服务器成本。

- 站点目录与基础价格数据来自开源数据集 [adsorgcn/zzzlist](https://github.com/adsorgcn/zzzlist)（MIT 协议）
- 在线状态与延迟由 `probe.py` 每日实测（GitHub Actions 定时运行）

## 仓库结构

```
index.html                        # 单文件静态站（内联 CSS/JS，fetch data/latest.json 渲染）
data/latest.json                  # 最新一期探测数据（Actions 每日自动更新并提交）
probe.py                          # 每日探测脚本（仅标准库）
.github/workflows/daily-probe.yml # 每天北京时间 04:30 跑探测并提交数据
.github/workflows/pages.yml       # 推送 main 后自动部署到 GitHub Pages
```

## 部署步骤（站长操作，约 10 分钟）

### 1. 建仓库并推送

在 GitHub 新建一个**公开**仓库 `poke5833/token-rank`（不要勾选自动生成 README），然后在本地把本目录推上去：

```bash
cd repo
git init -b main
git add .
git commit -m "feat: Token比价榜首版"
git remote add origin https://github.com/poke5833/token-rank.git
git push -u origin main
```

### 2. 开启 Actions 写权限

仓库 **Settings → Actions → General → Workflow permissions**，选
**Read and write permissions** 并保存（每日探测需要把 `data/latest.json` 提交回来）。

### 3. 开启 GitHub Pages

仓库 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**。
之后每次推送 `main`（包括每日数据提交）都会自动重新部署。
站点地址为 `https://poke5833.github.io/token-rank/`（绑定自定义域名后为 `https://tokenrank.is-a.dev/`）。

### 4. 手动跑一次每日探测（可选，验证链路）

仓库 **Actions → 每日探测 → Run workflow**。跑完后 `data/latest.json` 会被更新提交，
Pages 随之自动刷新。之后每天北京时间 04:30 自动执行。

### 5. 绑定免费域名 tokenrank.is-a.dev

先向 is-a.dev 申请子域名（域名批下来之前不要放 `CNAME` 文件，以免 github.io 地址先跳到打不开的域名）：

1. Fork [is-a-dev/register](https://github.com/is-a-dev/register)，新增文件
   `domains/tokenrank.json`，内容为：

   ```json
   {"owner":{"username":"poke5833"},"records":{"CNAME":"poke5833.github.io"}}
   ```

2. 向该仓库提 Pull Request（简单说明站点是 AI 中转站比价工具），志愿者审核合并后
   `tokenrank.is-a.dev` 即生效（已确认该名字未被注册）。
3. 回到本站仓库新建文件 `CNAME`（内容一行 `tokenrank.is-a.dev`），再到 **Settings → Pages → Custom domain** 填 `tokenrank.is-a.dev`，
   勾选 **Enforce HTTPS**（证书签发需要等几分钟到几小时）。

> 注意：is-a.dev 要求子域名与软件开发相关；PR 合并前自定义域名打不开，
> 可先用 `https://poke5833.github.io/token-rank/` 访问。

## 本地开发

```bash
python3 probe.py --limit 20     # 只测前 20 家，快速验证脚本
python3 probe.py                # 全量 547 家（约 1–3 分钟）
python3 -m http.server 8000     # 本地预览，打开 http://localhost:8000
```

## 数据与免责

价格为折算到手价（美元/百万 token），来自公开接口与开源数据集，可能滞后或与各站实际扣费有出入；
在线状态为每日单次探测结果。数据仅供参考，充值前请先小额试充自行核实。
