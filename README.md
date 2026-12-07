# AI Blog Generator

Turn any YouTube video into a well-structured blog post. Paste a link, and the app fetches the video's title and transcript, sends them to a locally running AI model, and returns a ready-to-read article — saved to your account so you can revisit it any time.

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)
![Ollama](https://img.shields.io/badge/AI-Ollama%20(local)-000000)

---

## Table of Contents

- [Features](#features)
- [How It Works](#how-it-works)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Environment Variables](#environment-variables)
  - [Running the App](#running-the-app)
- [Usage](#usage)
- [Routes](#routes)
- [Data Model](#data-model)
- [Known Limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)

---

## Features

- **YouTube to blog in one click** — paste a video link and get a full article with an introduction, headed sections, and a conclusion.
- **Free, local AI** — blog posts are written by an open model running on your own machine through [Ollama](https://ollama.com). No API key or usage fees.
- **User accounts** — sign up, log in, and log out using Django's built-in authentication, with password strength validation.
- **Saved blog posts** — every generated post is stored per user and listed on a *Saved Blog Posts* page, with a detail view for each article.
- **Private by default** — users can only see and open their own posts.
- **Responsive UI** — clean, mobile-friendly pages with a loading indicator while a blog is being generated.
- **Admin dashboard** — browse, search, and filter all blog posts through the Django admin.

## How It Works

```
 YouTube link
      │
      ▼
 1. Validate link & extract video ID
      │
      ▼
 2. Fetch video title          (YouTube oEmbed endpoint)
      │
      ▼
 3. Fetch transcript           (youtube-transcript-api)
      │
      ▼
 4. Generate blog post         (local LLM via Ollama)
      │
      ▼
 5. Save to database & return JSON to the page
```

The front end sends the link to the `/generate-blog/` endpoint with `fetch`, shows a loader while the server works, and renders the returned article without reloading the page.

## Tech Stack

| Layer       | Technology                                                        |
|-------------|-------------------------------------------------------------------|
| Backend     | Python, Django 6.1                                                |
| Database    | PostgreSQL (via `psycopg`)                                        |
| AI          | Ollama (default model: `qwen3.5:4b`), accessed through its OpenAI-compatible API with the `openai` Python client |
| YouTube     | `youtube-transcript-api`, YouTube oEmbed                          |
| Frontend    | Django templates, HTML, CSS, vanilla JavaScript                   |
| Config      | `python-dotenv` (`.env` file)                                     |

## Project Structure

```
AI-Blogging/
├── ai_blogging/                 # Django project
│   ├── settings.py              # Settings (reads DB and AI config from .env)
│   ├── urls.py                  # Root URLs: /admin/ and the blog app
│   └── blog/                    # Blog app
│       ├── models.py            # BlogPost model
│       ├── views.py             # Pages, auth, and the generate-blog endpoint
│       ├── urls.py              # App routes
│       ├── admin.py             # Admin configuration
│       └── migrations/
├── templates/
│   └── frontend/
│       ├── index.html           # Home page: link input + generated blog
│       ├── login.html
│       ├── signup.html
│       ├── all-blogs.html       # Saved Blog Posts list
│       └── blog-details.html    # Single blog post
├── manage.py
└── requirements.txt
```

## Getting Started

### Prerequisites

- **Python** 3.12 or newer
- **PostgreSQL** (tested with version 18)
- **Ollama** — [download here](https://ollama.com/download)

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/Muhammad46Shams/AI-Blogging.git
   cd AI-Blogging
   ```

2. **Create and activate a virtual environment**

   ```bash
   python3 -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Create the PostgreSQL database**

   ```bash
   createdb -U postgres ai_blog_db
   ```

   Or create it in pgAdmin.

5. **Download an AI model with Ollama**

   ```bash
   ollama pull qwen3.5:4b
   ```

   Any chat model available in Ollama will work; set its name in `OLLAMA_MODEL` (see below).

### Environment Variables

Create a `.env` file in the project root (it is already listed in `.gitignore` and must never be committed):

```env
# PostgreSQL
DB_NAME=ai_blog_db
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432

# Ollama (local AI — no API key required)
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen3.5:4b
```

| Variable          | Description                                  | Default                        |
|-------------------|----------------------------------------------|--------------------------------|
| `DB_NAME`         | PostgreSQL database name                     | —                              |
| `DB_USER`         | PostgreSQL user                              | —                              |
| `DB_PASSWORD`     | PostgreSQL password                          | —                              |
| `DB_HOST`         | Database host                                | —                              |
| `DB_PORT`         | Database port                                | —                              |
| `OLLAMA_BASE_URL` | Ollama's OpenAI-compatible API address       | `http://localhost:11434/v1`    |
| `OLLAMA_MODEL`    | Model used to write blog posts               | `qwen3.5:4b`                   |

### Running the App

1. **Apply database migrations**

   ```bash
   python manage.py migrate
   ```

2. **(Optional) Create an admin account**

   ```bash
   python manage.py createsuperuser
   ```

3. **Make sure Ollama is running** — open the Ollama app, or run `ollama serve`.

4. **Start the development server**

   ```bash
   python manage.py runserver
   ```

5. Open **http://127.0.0.1:8000/** in your browser.

## Usage

1. **Sign up** for an account (or log in).
2. On the home page, paste a YouTube link, for example `https://www.youtube.com/watch?v=VIDEO_ID`.
3. Click **Generate Blog**. Generation usually takes 30 seconds or more, depending on the video length and your hardware.
4. The article appears below the form and is saved automatically.
5. Open **Saved Blog Posts** in the navigation bar to browse your previous posts, and click any post to read it in full.

Supported link formats: `youtube.com/watch?v=…`, `youtu.be/…`, `youtube.com/shorts/…`, and `youtube.com/embed/…`.

## Routes

| URL                          | Method | Auth required | Description                              |
|------------------------------|--------|:-------------:|------------------------------------------|
| `/`                          | GET    | ✅            | Home page with the blog generator         |
| `/signup/`                   | GET/POST | —           | Create an account                         |
| `/login/`                    | GET/POST | —           | Log in                                    |
| `/logout/`                   | GET    | —             | Log out                                   |
| `/all-blogs/`                | GET    | ✅            | List of the user's saved blog posts       |
| `/blog-details/<id>/`        | GET    | ✅            | Full view of one of the user's posts      |
| `/generate-blog/`            | POST   | ✅            | JSON API: generates and saves a blog post |
| `/admin/`                    | —      | Staff         | Django admin                              |

### `POST /generate-blog/`

**Request** (JSON, with a CSRF token in the `X-CSRFToken` header):

```json
{ "link": "https://www.youtube.com/watch?v=VIDEO_ID" }
```

**Success response** — `200 OK`:

```json
{ "id": 1, "title": "Video title", "content": "Generated blog post…" }
```

**Error response** — `400`, `401`, `405`, or `502`:

```json
{ "error": "This video has no captions, so a transcript could not be found." }
```

## Data Model

**`BlogPost`**

| Field               | Type                    | Notes                                   |
|---------------------|-------------------------|-----------------------------------------|
| `user`              | ForeignKey → `User`     | Owner of the post; deleted with the user |
| `youtube_title`     | CharField (300)         | Title of the source video               |
| `youtube_link`      | URLField (500)          | Link that was submitted                 |
| `generated_content` | TextField               | The AI-written blog post                |
| `created_at`        | DateTimeField           | Set automatically on creation           |

Posts are ordered newest first.

## Known Limitations

- **Videos must have captions.** The transcript is taken from YouTube's captions (manual or auto-generated). Videos without captions cannot be converted yet.
- **YouTube rate limiting.** Transcripts are fetched without an official API, and YouTube may temporarily block an IP address that sends many requests in a short time. Cloud hosting providers' IP ranges are often blocked. A proxy or an alternative transcript source is recommended for production.
- **Generation speed depends on your hardware**, since the AI model runs locally.
- **Development settings.** `DEBUG` is on and the `SECRET_KEY` is set in `settings.py`. Move the secret key to `.env`, turn `DEBUG` off, and configure `ALLOWED_HOSTS` before deploying.

## Roadmap

- [ ] Fallback transcript source (e.g. `yt-dlp`) and speech-to-text for videos without captions
- [ ] Edit and delete saved blog posts
- [ ] Export posts as Markdown or PDF
- [ ] Choose the AI model and blog tone from the UI
- [ ] Production-ready configuration and deployment guide

## Contributing

Contributions, issues, and feature requests are welcome.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "Add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Open a pull request
