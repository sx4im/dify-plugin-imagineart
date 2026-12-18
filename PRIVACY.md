# Privacy policy — ImagineArt plugin for Dify

Effective date: 2026-12-18. Maintainer/contact: Saim Shafique, msaimshafique4664@gmail.com.

This plugin sends your ImagineArt API key in an HTTPS Authorization header to `api.imagine.art`, and only there. It sends the inputs you configure for each tool run: prompts, model options, and the image or audio URLs you provide. Those inputs may contain personal information if you include it. The API also receives ordinary connection metadata, such as the Dify server's IP address, and the usage information needed to run and bill generations.

The plugin has no database, telemetry, or storage of its own. It does not fetch the image or audio URLs you pass in; the ImagineArt API fetches them to run the generation. Results come back as signed output URLs, which Dify may fetch or render under your deployment's policies.

How ImagineArt processes and retains API inputs and outputs is covered by ImagineArt's own privacy policy and terms, linked from https://imagine.art. Dify handles credential storage and workflow history on your deployment.

Only submit content you are authorized to process. To stop sending data, remove the credential in Dify or revoke the key at platform.imagine.art.
