# IGNIS (deployable)

## Put it online (Render, free)
1. Create a GitHub repo and upload everything in this folder (`.env` is ignored, never upload it).
2. On render.com: New > Web Service > pick the repo. Build command `pip install -r requirements.txt`, start command `gunicorn app:app`.
3. Add environment variables: `GROQ_API_KEY` (your Groq key) and `ACCESS_CODE` (any passcode you choose).
4. Deploy. Open the `https://....onrender.com` link. The first time it asks for your access code.

Free hosting sleeps after inactivity, so the first load can take about a minute.

## Run on your own PC instead
`pip install -r requirements.txt`, copy `.env.example` to `.env`, fill it, run `python app.py`, open http://127.0.0.1:5000

## Notes
- `memory.txt` is your identity + modes + context. Edit it and redeploy to change it.
- Chats and learned facts are stored in the browser on each device (Knowledge tab lists and deletes facts).
