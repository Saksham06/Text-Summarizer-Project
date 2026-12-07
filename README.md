# Text Summarizer

A browser app, JSON API, and command-line tool for condensing English articles, reports, and notes. The summarizer picks sentences from the source and presents them in their original order. It runs locally without an API key or model download.

![Text Summarizer demo reducing a community garden article from 115 to 62 words](docs/demo.png)

## Try it locally

With Python 3.10 or newer, run these commands from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

On macOS or Linux, activate the environment with `source .venv/bin/activate`.

Open [http://127.0.0.1:5000](http://127.0.0.1:5000). Select **Try a sample**, choose **Brief**, **Balanced**, or **Detailed**, then select **Summarize**. Switch between a paragraph and bullet points, copy the result, and compare the word counts.

## Command line and API

```sh
python main.py article.txt --length brief --bullets
echo "Public libraries lend tools. Librarians teach repair workshops. Residents can borrow tools with a library card." | python main.py --length balanced
```

Send a JSON object to `POST /api/summarize` while the app is running. The optional `length` defaults to `balanced`. The response includes the joined summary, individual sentences, both word counts, and the percentage reduction in words.

```json
{
  "text": "The library opened a garden. Volunteers grew vegetables. A food pantry received the first harvest.",
  "length": "brief"
}
```

Blank or invalid input returns `400`, an oversized request body returns `413`, and a non-JSON request returns `415`. Error responses have an `error` field.

## How it works

1. Split the input into sentences, accounting for common abbreviations.
2. Score each sentence using the frequency of its meaningful terms across sentences, normalized by sentence length, with a small preference for earlier sentences.
3. Remove duplicates and penalize vocabulary overlap with sentences already selected.
4. Keep roughly 25%, 40%, or 60% of the unique sentences, rounded up, and restore source order.

The app accepts up to 20,000 characters and works best on English prose with clear sentence breaks. Short passages may produce the same result at several length settings. Extracted sentences can lose surrounding context, especially when they refer back to sentences the app skipped.

## Verification and container

```sh
python -m unittest discover -s tests -v
docker build -t text-summarizer .
docker run --rm -p 8000:8000 text-summarizer
```

The container serves the app at [http://127.0.0.1:8000](http://127.0.0.1:8000). GitHub Actions runs the tests on Python 3.10 and 3.13.

## License

[MIT](LICENSE)
