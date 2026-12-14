JARVIS Interview Coach - deploy anywhere (no build step)
Files: index.html, manifest.json, sw.js, icon-192.png, icon-512.png

EASIEST (2 minutes): Netlify Drop
1. Go to app.netlify.com/drop and sign in.
2. Drag this whole folder onto the page. You get a https link.
3. Open the link on your phone in Chrome > menu (3 dots) > Add to Home screen / Install app.

OTHER: Vercel (drag folder), GitHub Pages, Cloudflare Pages. It must be https (the mic needs it).
You can also test on your laptop: open the folder in a terminal and run  python3 -m http.server 8000  then visit http://localhost:8000

FIRST USE
1. Open Settings, pick Google Gemini, paste your free key from aistudio.google.com/apikey, Save.
2. Upload your resume and press "Read resume & start".
Your key and records stay only in your own browser. Never put your key inside the files before deploying.
