# 🎬 MovieSpace

MovieSpace is a movie discovery and management web application
inspired by IMDb, built using Django.

The platform allows visitors to explore movies, discover actors,
browse movie galleries, write reviews, and manage movie and actor
records without requiring authentication.

Developed as part of the Web Development Bootcamp at Tuwaiq Academy.

---

## ✨ Features

### 🎥 Movies

- Browse all available movies.
- Search movies by title.
- Filter movies by category and age rating.
- Combine search and multiple filters.
- View detailed movie information.
- Add, edit, and delete movies.
- Upload and replace movie posters.
- Manage movie gallery images.
- Select multiple actors for each movie.

### 👥 Actors

- Browse and search actors by name.
- View actor profiles and biographies.
- Explore each actor's filmography.
- Add, edit, and delete actors.
- Upload and replace profile images.

### ⭐ Reviews

- Submit movie reviews without authentication.
- Rate movies on a scale from 1 to 5.
- Automatically calculate average movie ratings.
- Display the latest reviews on the homepage.

### 🎨 User Interface

- Modern cinematic dark theme.
- Responsive design.
- Reusable template components.
- Interactive image galleries.
- Image previews before uploading.
- Drag-and-drop image uploads.
- Searchable cast selection.
- Delete confirmation pages.
- Success and validation messages.
- Custom SVG favicon.

---

## 🛠️ Technologies Used

| Technology | Purpose |
|------------|---------|
| Python | Backend programming |
| Django | Web framework |
| Django ORM | Database management |
| SQLite | Database |
| HTML5 | Page structure |
| CSS3 | Styling and responsive layouts |
| JavaScript | Interactive features |
| Pillow | Image processing |
| Bootstrap Icons | Interface icons |
| Git & GitHub | Version control |

---

## 🏗️ Architecture

MovieSpace follows Django's Model-View-Template (MVT)
architecture and uses function-based views.

The project is divided into three applications:

| Application | Responsibility |
|-------------|----------------|
| core | Homepage and shared functionality |
| movies | Movies, reviews, and galleries |
| actors | Actor profiles and filmography |

---

## 🗄️ Database Models

### Movie

- Title
- Description
- Release year
- Category
- Age rating
- Cast
- Featured image

### Actor

- Name
- Biography
- Avatar

### Review

- Movie
- Review text
- Score (1–5)
- Creation date

### MovieImage

- Movie
- Image

---

## 🔗 Database Relationships

```mermaid
erDiagram
    MOVIE }o--o{ ACTOR : cast
    MOVIE ||--o{ REVIEW : receives
    MOVIE ||--o{ MOVIE_IMAGE : contains

    MOVIE {
        int id PK
        string title
        text description
        int release_year
        string category
        string age_rating
        string featured_image
    }

    ACTOR {
        int id PK
        string name
        text bio
        string avatar
    }

    REVIEW {
        int id PK
        int movie_id FK
        text text
        int score
        datetime created_at
    }

    MOVIE_IMAGE {
        int id PK
        int movie_id FK
        string image
    }
```

- **Many-to-Many:** Movies and Actors.
- **One-to-Many:** Movies and Reviews.
- **One-to-Many:** Movies and Gallery Images.

Django ORM manages all database relationships.

Deleting a movie removes its associated review and gallery
records without deleting the actors.

Deleting an actor removes their cast relationships without
deleting the associated movies.

---

## 📂 Project Structure

```text
LAB_MOVIESPACE/
│
├── MovieSpace/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── apps/
│   ├── core/
│   ├── movies/
│   └── actors/
│
├── templates/
│   ├── base.html
│   ├── components/
│   ├── core/
│   ├── movies/
│   └── actors/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── media/
│   ├── movies/
│   └── actors/
│
├── manage.py
├── requirements.txt
├── db.sqlite3
├── .gitignore
└── README.md
```

---

## 📄 Available Pages

| Page | URL |
|------|-----|
| Home | `/` |
| All Movies | `/movies/` |
| Movie Details | `/movies/<id>/` |
| Add Movie | `/movies/add/` |
| Edit Movie | `/movies/<id>/edit/` |
| Delete Movie | `/movies/<id>/delete/` |
| All Actors | `/actors/` |
| Actor Details | `/actors/<id>/` |
| Add Actor | `/actors/add/` |
| Edit Actor | `/actors/<id>/edit/` |
| Delete Actor | `/actors/<id>/delete/` |

---

## 🚀 Installation and Setup

### 1. Clone the repository

Clone the repository and open the project directory.

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Populate sample data (Optional)

```bash
python manage.py seed_movies
```

The custom management command populates the database
with sample movies, actors, images, and demo reviews.

Running the command again does not duplicate existing
seed records.

### 7. Run the development server

```bash
python manage.py runserver
```

### 8. Open the website

Visit:

http://127.0.0.1:8000/

---

## 📊 Sample Dataset

The project includes an educational sample dataset:

| Content | Quantity |
|---------|----------|
| Movies | 12 |
| Actors | 33 |
| Cast Relationships | 45 |
| Movie Posters | 12 |
| Actor Avatars | 33 |
| Gallery Images | 24 |
| Demo Reviews | 36 |
| Total Images | 69 |

Images are stored locally and optimized using Pillow
to reduce storage usage and improve loading performance.

The reviews are fictional demonstration content created
for educational and testing purposes.

---

## 🔐 Authentication

This project intentionally does not require user accounts,
registration, or login, following the original lab
requirements.

Visitors can manage movies and actors and submit reviews
directly through the website.

The application is designed for educational use and is
not intended for unrestricted public production deployment.

---

## 🧪 Validation and Verification

The project uses:

- Django ModelForms.
- Server-side input validation.
- CSRF protection.
- HTTP GET for searching and filtering.
- HTTP POST for saving and deleting records.
- ImageField validation.
- Delete confirmation pages.
- Django ORM relationship management.

Run Django's system checks:

```bash
python manage.py check
```

---

## 🎯 Learning Objectives

This project demonstrates:

- Django Model-View-Template architecture.
- Function-based views.
- CRUD operations.
- Django ORM.
- Many-to-Many relationships.
- ForeignKey relationships.
- Reverse relationships.
- QuerySet filtering.
- ModelForms and validation.
- Template inheritance and includes.
- Static and media file management.
- Image uploads and processing.
- Custom management commands.
- Responsive web design.

---

## 👨‍💻 Developer

**Abdulrahman Abdulaziz Al-Qahtani**

- Computer Science Graduate
- Web Development Trainee — Tuwaiq Academy
- GitHub: [AAQ224](https://github.com/AAQ224)

---

## 🎓 Acknowledgments

Developed as an educational project during the
Web Development Bootcamp at Tuwaiq Academy.

This project is inspired by IMDb and is not affiliated
with IMDb or any movie production company.

Movie information and images are used for educational
and demonstration purposes.

---

**Built with Python, Django, and a passion for technology.**