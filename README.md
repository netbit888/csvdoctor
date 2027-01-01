# CsvDoctor

零依赖 CSV / Excel 数据体检工具：命令行 + Windows 桌面应用。自动识别编码与分隔符，检查表头、行结构、类型、缺失与异常值，输出健康分、问题清单（含行号）、列概览和 JSON 报告。支持多文件批量体检与汇总。全本地只读处理，不上传、不修改源文件。

![CsvDoctor 演示：CSV 体检、Excel 体检与多文件队列](docs/demo.gif)

## 桌面版（Windows）

从 Releases 下载任一形式：

- **安装器** `CsvDoctor-Setup-0.3.0.exe`：免管理员权限，默认安装到 `%LOCALAPPDATA%\CsvDoctor`，创建桌面/开始菜单入口与卸载程序。
- **便携包** `CsvDoctor-portable-v0.3.0.zip`：解压后双击 `CsvDoctor.cmd`，无需安装。

一次拖入或选择多个 `.csv` / `.tsv` / `.txt` / `.xlsx` / `.xlsm` 文件；上方文件列表可点击切换查看各文件详情与汇总，支持「载入示例脏数据」「载入示例 Excel」及导出 JSON 报告。

桌面版以 Microsoft Edge App 模式打开独立无地址栏窗口，需要本机已安装 Edge。Excel 读取用浏览器原生 `DecompressionStream('deflate-raw')` + 内置 XML 解析，计算全部在本地完成。

## 命令行版

```bash
python csvdoctor.py data.csv                       # 单文件终端报告
python csvdoctor.py a.csv b.xlsx orders/           # 多文件 / 目录批量体检与汇总
python csvdoctor.py "data/*.csv" --json report.json # 通配符 + 机读报告，可接 CI
python csvdoctor.py book.xlsx --sheet 订单明细      # 指定 Excel 工作表
python csvdoctor.py data.csv --fail-on warn        # 达到 WARN 返回退出码 1
python csvdoctor.py --demo                         # 内置脏数据演示
python -m unittest test_csvdoctor.py               # 11 项单元测试
```

仅依赖 Python 3 标准库；Excel（`.xlsx` / `.xlsm`）用 `zipfile` + `xml.etree.ElementTree` 读取，默认第一张工作表。

## 检查项

- 编码（UTF-8 / UTF-8 BOM / GB18030）与分隔符（`,` `;` `\t` `|`）自动识别
- 表头：空列名、重复列名、列名首尾空格
- 行级：列数不符、全空行、完全重复行
- 列级：类型推断、数值混用文本、负值、IQR 离群值、日期列倒序、高缺失率（≥30%）、单元格首尾空格
- 输出：健康分（0–100）、ERROR/WARN/INFO 计数、问题定位行号、列概览表；批量模式输出汇总表与逐文件问题

## 限制

- 仅支持 `.xlsx` / `.xlsm`，不支持旧版二进制 `.xls`（请先另存为 `.xlsx`）。
- 桌面版 Excel 解压需支持 `deflate-raw` 的新版 Edge；不支持自定义工作表选择（默认第一张表，CLI 可用 `--sheet`）。
- 只读检查，不提供自动修复；检查结果需人工复核。

## GitHub Actions 集成

仓库内含两个可直接复用的工作流：

- `.github/workflows/ci.yml`：Python 3.11 / 3.12 / 3.13 跑单元测试 + CLI 回归门禁。
- `.github/workflows/data-gate.yml`：数据门禁示例——把待入库的 CSV / Excel 放进 `data/`，出现 ERROR 时阻断并上传 JSON 报告（`--fail-on error`）。

在自己的仓库里复用：把 `csvdoctor.py` 复制到仓库，然后加一步：

```yaml
- name: 数据体检
  run: python csvdoctor.py data --json report.json --fail-on error
```

## 构建

```bash
python desktop/build_icon.py                      # 生成多尺寸 ICO / PNG 图标
python desktop/generate_shortcut.py               # 生成桌面 .lnk 快捷方式
"C:/Program Files (x86)/Inno Setup 6/ISCC.exe" desktop/installer.iss
```

## 文档

- [发布说明](RELEASE_NOTES.md)（v0.3.0，含安装方式与 SHA256）
- [更新日志](CHANGELOG.md)

## 隐私与权限

只读源文件；不联网、不写注册表、不设开机自启。桌面版与 CLI 版共享同一套检查规则。

## License

MIT
