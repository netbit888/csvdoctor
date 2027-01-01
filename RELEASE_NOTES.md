# CsvDoctor v0.2.0 发布说明

发布日期：2027-01-01 · 许可证：MIT · 仓库：https://github.com/netbit888/csvdoctor

## 这次发布了什么

CsvDoctor 是零依赖的 CSV 数据体检工具，用于在处理订单表、报表、实验数据前快速发现脏数据。桌面版和命令行版共用同一套检查规则，全部在本地只读运行。

- **Windows 桌面应用**：拖入 CSV 或点选文件即出体检报告；支持「载入示例脏数据」和导出 JSON 报告。
- **零依赖 Python CLI**：单文件 `csvdoctor.py`，仅用 Python 3 标准库，可接 CI（`--fail-on error|warn|never` 控制退出码）。
- **自动识别**：UTF-8 / UTF-8 BOM / GB18030 编码，`,` `;` `\t` `|` 分隔符。
- **14 类检查**：空表/空表头/空列名/重复列名、列名与单元格首尾空格、列数不符、全空行、完全重复行、数值混用文本、负值、IQR 离群值、时间列倒序、高缺失率（≥30%）。
- **输出**：健康分（0–100）、ERROR/WARN/INFO 计数、问题定位行号、列概览、JSON 报告。

## 安装与运行

| 形式 | 文件 | 用法 |
|---|---|---|
| 免管理员安装器 | `CsvDoctor-Setup-0.2.0.exe` | 双击安装，默认 `%LOCALAPPDATA%\CsvDoctor`，含桌面/开始菜单入口与卸载程序 |
| 便携包 | `CsvDoctor-portable-v0.2.0.zip` | 解压后双击 `CsvDoctor.cmd`，无需安装 |
| 命令行 | `csvdoctor.py` | `python csvdoctor.py data.csv [--json out.json] [--fail-on warn]` |

桌面版以 Microsoft Edge App 模式打开独立无地址栏窗口，需本机已安装 Edge。

## 校验和（SHA256）

| 文件 | 大小（字节） | SHA256 |
|---|---|---|
| `CsvDoctor-Setup-0.2.0.exe` | 2,049,005 | `8ca258ab556a7769da90ae58fece7721af30634cae61c2877a1e1b8c9621532b` |
| `CsvDoctor-portable-v0.2.0.zip` | 12,642 | `26b9eb079edc34fb8bad28b99fd7206e90974f48d2a7f269ccc220024e9e5e57` |

下载后可用 `certutil -hashfile <文件> SHA256` 核对。

## 验证记录

- 6/6 单元测试通过（`python -m unittest test_csvdoctor.py`）
- 桌面版与 CLI 版示例数据结果一致：健康分 74/100，ERROR 1 / WARN 5 / INFO 1，检出 7 类问题
- 安装器静默安装实测通过，桌面快捷方式指向安装目录，独立窗口可见
- 发布前敏感信息扫描 0 命中

## 已知限制

- 桌面版依赖本机 Microsoft Edge；当前为 Edge App 模式本地应用，不是原生编译 exe。
- 仅支持 CSV；暂不支持 Excel（.xlsx/.xls）、多文件批量对比与自定义规则。
- 只读检查，不提供自动修复；检查结果为启发式判断，离群值与异常需人工复核。

## 隐私与权限

只读源文件；不联网、不上传、不修改原文件、不写注册表、不设开机自启。

## 反馈与更新记录

问题与建议：https://github.com/netbit888/csvdoctor/issues
版本变更详见 [CHANGELOG.md](CHANGELOG.md)。
