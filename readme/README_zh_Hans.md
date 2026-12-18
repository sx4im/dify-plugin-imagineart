# ImagineArt for Dify

在 Dify 工作流、Chatflow 和 Agent 中，通过 [ImagineArt API](https://platform.imagine.art/docs) 使用 ImagineArt 自有模型生成和编辑图片，并制作短 Frame 视频。

源代码仓库：https://github.com/sx4im/dify-plugin-imagineart
联系方式：msaimshafique4664@gmail.com

## 工具

| 工具 | 模型 | 功能 |
| --- | --- | --- |
| 生成图片 | `imagineart-2.0`（默认）、`imagineart-1.5-pro`、`imagineart-1.5` | 根据文本提示词生成图片。所有模型支持宽高比；20 种命名风格适用于 1.5 模型。 |
| 编辑图片 | `imagineart-2.0-edit` | 文本指令加 1 到 3 个公开图片 URL。第一个 URL 是要编辑的照片，其余为参考图。 |
| 生成 Frame 视频 | `imagineart-frame-1.0` | 一张图片 URL 加一段音频 URL（1 到 60 秒）生成 480p 或 720p 说话视频。 |

每个工具会提交任务并轮询直到完成，然后返回 `generation_id`、`model`、`status` 以及供下游节点使用的 `image_urls` 或 `video_urls`。输出 URL 带签名，约一周后过期，需要保留的结果请及时下载。

## 设置

1. 从 Dify Marketplace 安装插件，或将 `.difypkg` 作为本地包上传。
2. 在 [platform.imagine.art](https://platform.imagine.art) 的 API keys 中创建 API 密钥并为账户充值。生成按结果付费，没有免费额度，失败的生成会退款。
3. 在 Dify 中打开插件的授权设置，粘贴密钥。保存时会向 API 验证密钥。
4. 在工作流或 Agent 中添加工具节点，填写提示词和选项。

插件需要能通过 HTTPS 访问 `api.imagine.art`。图片和音频输入必须是公开的 https URL，并在生成完成前保持可访问。本地文件请先通过 ImagineArt assets API 上传，再传入返回的 URL。

## 说明

- 提示词最多 2000 个字符（Frame 视频提示词最多 500 个）。
- 生成超过 10 分钟仍在运行时会停止轮询并报告 generation id，可在 ImagineArt API 历史记录中查看。
- 当前模型价格见 [platform.imagine.art](https://platform.imagine.art)，也可通过 `GET https://api.imagine.art/v1/cost` 查询。

## 许可证

MIT。见 [LICENSE](LICENSE)。
