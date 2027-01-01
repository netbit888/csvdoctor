# CsvDoctor v0.3.0 发布说明

发布日期：2027-01-01 · 许可证：MIT · 仓库：https://github.com/netbit888/csvdoctor

## 这次更新了什么

- **Excel 支持**：桌面版与 CLI 均可直接体检 `.xlsx` / `.xlsm`（零第三方依赖）。自动读取共享字符串、内联字符串、数值、布尔与日期格式，日期序列号转为 ISO 日期，沿用同一套 14 类检查规则。
- **多文件批量体检**：桌面版可一次拖入或选择多个文件，上方列表显示每个文件的健康分与问题计数，点击切换详情，支持导出含汇总的批量 JSON；CLI 支持多个文件、目录与通配符，输出汇总表与逐文件问题。
- **CLI 新增**：`--sheet` 指定 Excel 工作表名或序号；批量报告 `format: "batch"` 含 `summary`（文件数、总行数、平均/最低分、问题计数）与 `files` / `errors`；单文件失败不影响其余文件。
- **桌面版新增**：「载入示例 Excel」按钮与多文件队列视图；版本升至 v0.3.0。

## 安装与运行

| 形式 | 文件 | 用法 |
|---|---|---|
| 免管理员安装器 | `CsvDoctor-Setup-0.3.0.exe` | 双击安装，默认 `%LOCALAPPDATA%\CsvDoctor`，含桌面/开始菜单入口与卸载程序 |
| 便携包 | `CsvDoctor-portable-v0.3.0.zip` | 解压后双击 `CsvDoctor.cmd`，无需安装 |
| 命令行包 | `csvdoctor-cli-0.3.0.zip` | 解压后含 `csvdoctor.py`、`test_csvdoctor.py`、README 与 LICENSE，仅需 Python 3 |
| 命令行 | `csvdoctor.py` | `python csvdoctor.py a.csv b.xlsx 目录/ [--json out.json] [--sheet 表名] [--fail-on warn]` |

桌面版以 Microsoft Edge App 模式打开独立无地址栏窗口，需本机已安装 Edge。

## 校验和（SHA256）

| 文件 | 大小（字节） | SHA256 |
|---|---|---|
| `CsvDoctor-Setup-0.3.0.exe` | 2,053,570 | `f8cfea34d46dffa634b3c98258780704c533ab41186bae9ba1f8cc1481758c63` |
| `CsvDoctor-portable-v0.3.0.zip` | 17,726 | `b91860c4bcca7006f77716e6d4513a6b288df8f7401c54f7893e4b1308f4ca6c` |
| `csvdoctor-cli-0.3.0.zip` | 14,424 | `8ae8b2ac59a5275404dba5fd8aa1b88db8790f40cbf2472b5d54f1fa6db32d25` |

下载后可用 `certutil -hashfile <文件> SHA256` 核对。

## 验证记录

- 11/11 单元测试通过（含 `.xlsx` 解析、工作表选择、批量汇总、目录展开、CLI 子进程）。
- 桌面版与 CLI 对同一 `.xlsx`（store 与 deflate 两种压缩）结果一致：88 分，均检出 `duplicate_rows`、`date_not_monotonic`、`type_mixed`、`negative_value`，日期列正确推断为 `date`。
- 桌面版多文件队列与切换、示例 CSV（74 分 / 7 类问题）均实测通过。
- 安装器静默安装到 `%LOCALAPPDATA%\CsvDoctor` 覆盖升级成功，独立窗口可见；发布前敏感信息扫描 0 命中。

## 已知限制

- 仅支持 `.xlsx` / `.xlsm`，不支持旧版二进制 `.xls`（请先另存为 `.xlsx`）。
- 桌面版 Excel 解压依赖新版 Edge 的 `DecompressionStream('deflate-raw')`，且默认读取第一张工作表（CLI 可用 `--sheet` 指定）。
- 只读检查，不提供自动修复；离群值与异常需人工复核。

## 隐私与权限

只读源文件；不联网、不上传、不修改原文件、不写注册表、不设开机自启。

## 反馈与更新记录

问题与建议：https://github.com/netbit888/csvdoctor/issues
版本变更详见 [CHANGELOG.md](CHANGELOG.md)。

---

## 历史版本：v0.2.0

首个公开发布版本（2027-01-01）：Windows 桌面应用 + 零依赖 Python CLI，14 类 CSV 检查，健康分、行号定位、列概览与 JSON 报告。

| 文件 | 大小（字节） | SHA256 |
|---|---|---|
| `CsvDoctor-Setup-0.2.0.exe` | 2,049,005 | `8ca258ab556a7769da90ae58fece7721af30634cae61c2877a1e1b8c9621532b` |
| `CsvDoctor-portable-v0.2.0.zip` | 12,642 | `26b9eb079edc34fb8bad28b99fd7206e90974f48d2a7f269ccc220024e9e5e57` |
