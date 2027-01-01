# 更新日志

本文件记录 CsvDoctor 的所有显著变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### Added

- 演示动图 `docs/demo.gif`（CSV 体检 → Excel 体检 → 多文件队列）与静态图 `docs/demo.png`，README 内嵌展示。
- GitHub Actions：`.github/workflows/ci.yml`（多版本 Python 单测 + CLI 回归门禁）与 `.github/workflows/data-gate.yml`（数据门禁示例）。
- 桌面版支持 `#demo` / `#demo-xlsx` / `#demo-both` 演示链接。

### Fixed

- 桌面版判断示例 Excel 文件名时未去掉尖括号，导致「载入示例 Excel」被当 CSV 解析。

## [0.3.0] - 2027-01-01

### Added

- Excel 支持：CLI 与桌面版均可读取 `.xlsx` / `.xlsm`（零第三方依赖），解析共享字符串、内联字符串、数值、布尔与日期格式，日期序列号转 ISO 日期，复用 14 类检查规则。
- 多文件批量体检：CLI 支持多个文件、目录递归与通配符，输出汇总表、逐文件问题与 `format: "batch"` 的 JSON 报告（含 `summary` / `files` / `errors`）；单文件失败不影响其余文件。
- 桌面版多文件队列：一次拖入或选择多个文件，列表显示健康分与问题计数，点击切换详情，多文件时导出批量 JSON。
- CLI 新增 `--sheet` 指定 Excel 工作表名或序号；桌面版新增「载入示例 Excel」。
- 新增 5 项单元测试，覆盖 Excel 解析、工作表选择、批量汇总、目录展开与 CLI 子进程。

### Changed

- 版本号统一至 0.3.0（CLI、桌面界面、安装器与便携包）。
- 单文件 JSON 报告新增 `format` 字段，原有字段保持不变。

### Verification

- 11/11 单元测试通过；桌面版与 CLI 对同一 `.xlsx`（store / deflate）结果一致（88 分，4 类相同问题码）。
- 桌面版多文件队列、示例 CSV、安装器覆盖升级与独立窗口启动实测通过；敏感信息扫描 0 命中。

### Known limitations

- 不支持旧版二进制 `.xls`；桌面版 Excel 解压需支持 `deflate-raw` 的新版 Edge，默认读取第一张工作表。

## [0.2.0] - 2027-01-01

首个公开发布版本。

### Added

- Windows 桌面应用：独立无地址栏窗口（Edge App 模式），支持文件拖放、点选文件、载入示例脏数据、导出 JSON 报告。
- 分发资产：免管理员权限安装器 `CsvDoctor-Setup-0.2.0.exe`（Inno Setup 6 编译，含桌面/开始菜单快捷方式与卸载入口）与便携包 `CsvDoctor-portable-v0.2.0.zip`。
- 应用图标：多尺寸 `icon.ico` / `icon.png` 与 `.lnk` 快捷方式生成脚本。
- 零依赖 Python CLI `csvdoctor.py`：终端报告、`--json` 机读报告、`--fail-on error|warn|never` CI 退出码、`--demo` 内置脏数据演示。
- 编码与分隔符自动识别：UTF-8 / UTF-8 BOM / GB18030，`,` `;` `\t` `|`。
- 14 类检查问题码：`empty_file`、`empty_header`、`blank_header_col`、`duplicate_header`、`header_whitespace`、`column_count_mismatch`、`empty_rows`、`duplicate_rows`、`type_mixed`、`negative_value`、`outliers_iqr`、`date_not_monotonic`、`cell_whitespace`、`high_missing`。
- 健康分（0–100）、ERROR/WARN/INFO 计数、问题行号定位、列概览表。
- 桌面版与 CLI 版共用同一套检查规则与示例数据。
- 6 项单元测试（`test_csvdoctor.py`）、README、RELEASE_NOTES、MIT LICENSE。

### Verification

- 单元测试 6/6 通过；示例数据桌面版与 CLI 版结果一致（74 分 / ERROR 1 / WARN 5 / INFO 1 / 7 类问题）。
- 安装器静默安装、桌面快捷方式目标、独立窗口启动均实测通过。
- 发布前敏感信息扫描 0 命中。

### Known limitations

- 桌面版需本机已安装 Microsoft Edge；非原生编译 exe。
- 仅支持 CSV，暂不支持 Excel、多文件批量对比与自定义规则。
- 只做检查，不做自动修复。

[Unreleased]: https://github.com/netbit888/csvdoctor/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/netbit888/csvdoctor/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/netbit888/csvdoctor/releases/tag/v0.2.0
