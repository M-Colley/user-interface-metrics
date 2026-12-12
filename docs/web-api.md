# Web application and API

## Starting the web application

The web application consists of a FastAPI server and a Vue frontend. Build the frontend once and start the server:

```sh
cd frontend && npm ci && npm run build && cd ..
uim serve --frontend-dir frontend/dist
```

The application is then available at <http://127.0.0.1:8888>. For frontend development, run `npm run dev` in `frontend/` and `uim serve` in a second terminal. The Vite development server forwards API and WebSocket requests to port 8888.

## Configuration

The server reads environment variables with the prefix `UIM_` or a `.env` file in the working directory.

| Variable | Default | Meaning |
| --- | --- | --- |
| `UIM_HOST` | `127.0.0.1` | Interface to bind |
| `UIM_PORT` | `8888` | Port |
| `UIM_ALLOWED_ORIGINS` | local origins on ports 8888 and 5173 | JSON list of origins allowed to call the API |
| `UIM_FRONTEND_DIR` | unset | Built frontend to serve at `/` |
| `UIM_STORE_DIR` | unset | Folder for inputs and results; nothing is stored if unset |
| `UIM_MAX_UPLOAD_BYTES` | 5 MiB | Maximum image size |
| `UIM_MAX_CONCURRENT_EVALUATIONS` | 2 | Evaluations that run at the same time |
| `UIM_ALLOW_PRIVATE_URLS` | `false` | Allow capturing private and loopback addresses |
| `UIM_BROWSER_CHANNEL` | unset | Playwright browser channel, for example `chrome` |
| `UIM_CAPTURE_TIMEOUT_MS` | 30000 | Page load timeout |
| `UIM_TOOLTIP_PROBES` | 10 | Icon-only controls without a static tooltip that capture hovers to detect tooltips; 0 disables |
| `UIM_WARM_UP` | `true` | Load the OCR models in the background at startup (5 to 8 s), so the first evaluation does not wait |

## Security

A public deployment needs the following settings:

- Keep `UIM_ALLOW_PRIVATE_URLS=false`. The server then refuses URLs that resolve to private, loopback, or reserved addresses and blocks such requests from captured pages. This prevents server-side request forgery against the internal network. DNS rebinding between the check and the request remains possible; run the server in an isolated network for full protection.
- Set `UIM_ALLOWED_ORIGINS` to the public origin of the application. The server rejects WebSocket connections from other origins.
- Place the server behind a reverse proxy with TLS and rate limiting. `UIM_MAX_CONCURRENT_EVALUATIONS` bounds CPU and memory use.

## REST API

| Method and path | Response |
| --- | --- |
| `GET /api/health` | Status and version |
| `GET /api/metrics` | Categories and the metadata of all metrics |
| `GET /api/references` | Available reference datasets with descriptions, and the default dataset of each GUI type |
| `GET /api/reference/{result_id}` | Reference histogram of a result: `dataset`, `description`, `n`, `edges`, `counts`, `quartiles`, `min`, `max`. Query parameters: `dataset` and `gui_type` (default `desktop`). 404 if the dataset or the result has no reference data |
| `POST /api/evaluate` | Full evaluation report; image results are included with `?include_images=true` |

The body of `POST /api/evaluate` has the same fields as the WebSocket `execute` message below. Validation errors return status 422, missing optional dependencies status 501. The interactive OpenAPI documentation is available at `/docs`.

## WebSocket API

A client opens `/ws` and sends one `execute` message:

```json
{
  "type": "execute",
  "input": "url",
  "url": "https://example.org",
  "metrics": ["m1", "m4", "m32"],
  "gui_type": "mobile"
}
```

For image input, set `"input": "image"` and send the image as a data URL in `data` (PNG, JPEG, or WebP), optionally with its `filename`. `metrics` is a list of metric IDs or an object that maps IDs to booleans. The optional `reference` selects the reference dataset for percentiles.

The server answers with a sequence of messages and closes the connection:

| Message | Content |
| --- | --- |
| `preview` | Normalized screenshot as Base64 PNG and `reference_dataset` (the dataset of the percentiles, or `null`) |
| `segments` | Visualization of the detected GUI elements, if a selected metric needs segments |
| `result` | One per metric: `metric`, `name`, `execution_time`, `error`, `skipped`, and `results` with `id`, `name`, `type`, `value`, `percentile`, `judgment`, `label` |
| `done` | Total `duration` in seconds |
| `error` | `code` (`validation`, `capture`, or `internal`), `message`, and `details` |

Every session ends with `done` or `error`. Metrics that do not apply to the input, for example DOM metrics for an uploaded image, arrive as `result` messages with `skipped: true` and the reason in `error`.
