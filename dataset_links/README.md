# Dataset and Resource Links

The application does not use a fixed external dataset for content generation. Content is generated dynamically based on the topic entered by the user using the Google Gemini API.

Images are retrieved or generated based on the user's topic using the configured image service. The generated content, captions, hashtags, and scheduling details are managed by the application.

The application uses the following services and tools (configure your own API keys where required; never commit secret keys to GitHub):

- **Google Gemini:** [https://ai.google.dev](https://ai.google.dev) – AI-based text and content generation.
- **MagicHour:** [https://magichour.ai](https://magichour.ai) – AI-powered image and video creation.
- **Pollinations AI:** [https://pollinations.ai](https://pollinations.ai) – AI image generation, if configured.
- **gTTS:** [https://gtts.readthedocs.io](https://gtts.readthedocs.io) – Text-to-speech voice narration.
- **SQLite:** [https://www.sqlite.org](https://www.sqlite.org) – Local storage of content and scheduling information.
- **Meta for Developers:** [https://developers.facebook.com](https://developers.facebook.com) – Instagram publishing integration, when configured.
