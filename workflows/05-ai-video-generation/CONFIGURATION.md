# Configuration

| Workflow node | Setup |
| --- | --- |
| On form submission | Attach an HTTP Basic Auth credential and use the form with authorized operators. |
| Veo 3 Fast API Processor and API Request: Check Task Status | Attach an HTTP Header Auth credential whose header name is `x-rapidapi-key`. Confirm the provider endpoint and model version. |
| Evaluate Prediction Status | Replace `REPLACE_WITH_VIDEO_DOWNLOAD_HOST` with the exact trusted public hostname serving the provider's video files, such as `media.example.com`. Enter only the hostname. |
| Upload File to Google Drive | Attach a Drive credential and replace `REPLACE_WITH_DRIVEID_1` and `REPLACE_WITH_FOLDERID_1`. Use a folder with the intended access policy. |
| All email nodes | Attach SMTP credentials. Set `REPLACE_WITH_SMTP_SENDER` and `REPLACE_WITH_NOTIFICATION_EMAIL` to the sender and test recipient addresses. |

The workflow polls at most five times. The initial wait is 35 seconds and subsequent checks are 30 seconds apart. Terminal failures, unexpected responses and incomplete output go to the failure notification. Successful output must be a single HTTPS video URL on the configured host. The workflow downloads without redirects, accepts an MP4 binary, and sends the Drive link after upload returns a usable file ID. Access follows the destination folder's permissions.
