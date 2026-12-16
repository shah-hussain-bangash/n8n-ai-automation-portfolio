# Configuration

| Integration | Setup |
| --- | --- |
| Slack Trigger | Connect a Slack test app. Subscribe to the `app_mention` bot event and configure the signing secret. Invite the app to the isolated test channel. |
| Send a message2 | Attach the Slack API bot credential for the same workspace. The bot needs permission to post in the destination channel. The workflow uses the channel and parent timestamp from the verified trigger event. |
| Google Gemini Chat Model1 | Attach the Gemini credential and select an available chat model for this deployment. |
| Simple Memory | Keep the session key based on workspace, Slack channel and parent timestamp. For multiple workers, use shared conversation storage to keep the same history accessible to each execution. |

Use a private test channel and mention the app at the root and inside the thread. The original export watches channels in the connected workspace. To scope rollout, set the Slack Trigger to the intended channel before activation.

[Slack app mention setup](https://docs.slack.dev/reference/events/app_mention/) · [Slack message posting](https://docs.slack.dev/reference/methods/chat.postMessage/)
