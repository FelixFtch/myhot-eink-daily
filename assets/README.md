# 字体与静态资产（Assets）

站点与墨水屏渲染器从这里读取开源字体文件，随附的 `NOTICE` 与 `LICENSE` 请一并保留：

| 目录 | 内容 | 用途与授权 |
|---|---|---|
| `og-fonts/` | Noto Sans SC 400/700（SIL Open Font License 1.1，见目录内 `LICENSE`） | 仅用于服务端生成网页 OpenGraph 分享卡片；网页正文使用系统字体 |
| `fonts/` | `DMSerifDisplay-Regular.ttf`、`SpaceMono-Bold.ttf`、`NotoSerifSC-700.ttf`（均为 SIL Open Font License 1.1） | 由 `reterminal-gen.py` 按当期面板实际出现的字符动态子集化为内嵌 `woff2`，渲染 `800×480` 1-bit 墨水屏日报 |

站点自身的图标、Logo 与报头字位于 `site/brand/`。
