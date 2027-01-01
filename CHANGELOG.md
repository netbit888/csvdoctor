# 更新日志

本文件记录 CsvDoctor 的所有显著变更，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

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

[Unreleased]: https://github.com/netbit888/csvdoctor/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/netbit888/csvdoctor/releases/tag/v0.2.0
