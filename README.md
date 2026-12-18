# ImagineArt for Dify

Generate and edit images and make short frame videos in Dify workflows, chatflows, and agents, using ImagineArt's own models through the [ImagineArt API](https://platform.imagine.art/docs).

Source repository: https://github.com/sx4im/dify-plugin-imagineart
Contact: msaimshafique4664@gmail.com

## Tools

| Tool | Model | What it does |
| --- | --- | --- |
| Generate Image | `imagineart-2.0` (default), `imagineart-1.5-pro`, `imagineart-1.5` | Text prompt to image. Aspect ratio on every model; the 20 named styles work on the 1.5 models. |
| Edit Image | `imagineart-2.0-edit` | A text instruction plus 1 to 3 public image URLs. The first URL is the photo to edit, the rest are references. |
| Generate Frame Video | `imagineart-frame-1.0` | One image URL plus one audio URL (1 to 60 seconds) becomes a talking-frame video at 480p or 720p. |

Each tool submits the job, polls until it finishes, and returns `generation_id`, `model`, `status`, and `image_urls` or `video_urls` for downstream nodes. Output URLs are signed and expire after about a week, so download anything you want to keep.

## Setup

1. Install the plugin from the Dify Marketplace, or upload the `.difypkg` as a local package.
2. Create an API key at [platform.imagine.art](https://platform.imagine.art) under API keys and add funds to the account. Generation is pay per result; there is no free tier, and failed generations are refunded.
3. In Dify, open the plugin's authorization settings and paste the key as the ImagineArt API key. Saving validates the key against the API.
4. Add a tool node to a workflow or agent and fill in the prompt and options.

The plugin needs outbound HTTPS access to `api.imagine.art`. Image and audio inputs must be public https URLs that stay reachable until the generation finishes. For a local file, upload it through the ImagineArt assets API first and pass the URL it returns.

## Notes

- Prompts are limited to 2000 characters (500 for the frame video prompt).
- A generation that is still running after 10 minutes stops polling and reports its generation id; you can find it in your ImagineArt API history.
- Current model prices are listed at [platform.imagine.art](https://platform.imagine.art) and through `GET https://api.imagine.art/v1/cost`.

## License

MIT. See [LICENSE](LICENSE).
