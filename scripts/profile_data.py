"""Everything the cards say lives here. Edit this file, then run render_cards.py."""

LOGIN = "Shahid138"

HERO = {
    "name": "Shahid Saifi",
    "role": "Frontend Developer",
    "prompt": "shahid@dev:~",
    "stack_line": "Next.js · React · TypeScript · Tailwind",
    "now": "building fast, typed, good-looking interfaces",
    "location": "India",
}

LINKS = [
    {"id": "github", "label": "GitHub", "value": "@Shahid138",
     "url": "https://github.com/Shahid138"},
    {"id": "linkedin", "label": "LinkedIn", "value": "in/shahid-saifi",
     "url": "https://linkedin.com/in/shahid-saifi"},
    {"id": "email", "label": "Email", "value": "shahidsaifi138@gmail.com",
     "url": "mailto:shahidsaifi138@gmail.com"},
]

STACK = [
    ("frontend", ["Next.js", "React", "TypeScript", "JavaScript", "Tailwind CSS", "CSS", "Vite"]),
    ("state & motion", ["Redux", "React Router", "Framer Motion", "Styled Components"]),
    ("backend & tools", ["Node.js", "Express", "MongoDB", "Mixpanel", "Git / GitHub", "C++", "C"]),
]

# (start_year_fraction, end_year_fraction, title, org, dates, kind)
TIMELINE = [
    (2021.0, 2024.5, "BCA", "Maharshi Dayanand University", "2021 – 2024", "edu"),
    (2025.33, 2025.75, "Frontend Developer", "PandaMatch Inc.", "May 2025 – Sep 2025", "work"),
    (2026.08, 2026.75, "Frontend Developer", "Sqaby Technologies", "Feb 2026 – Sep 2026", "work"),
]
TIMELINE_RANGE = (2021, 2027)

PROJECTS = {
    "swiftkeys": {
        "title": "SwiftKeys",
        "tagline": "React typing speed tester",
        "tags": ["React", "Redux", "Framer Motion", "Styled Components"],
        "live": "https://swiftkeys-black.vercel.app/",
        "code": "https://github.com/Shahid138/SwiftKeysFrontEnd",
    },
    "curency": {
        "title": "Curency",
        "tagline": "API-powered currency converter",
        "tags": ["React", "Node.js", "Express", "API proxy"],
        "live": "https://curency-two.vercel.app/",
        "code": "https://github.com/Shahid138/curency",
    },
}
