import json
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify
from PIL import Image, ImageOps

from apps.actors.models import Actor
from apps.movies.management.seed_data import ACTOR_BIOS, MOVIES
from apps.movies.models import Movie, MovieImage, Review

IMAGE_MANIFEST = Path(__file__).resolve().parents[1] / "seed_images.json"
TMDB_CDN = "https://image.tmdb.org/t/p"


def media_name(folder, name):
    return f"{folder}/seed_movies/{name}.jpg"


def save_image(job):
    name, source, size, bounds = job
    target = settings.MEDIA_ROOT / name
    if target.is_file():
        return 0

    with urlopen(f"{TMDB_CDN}/{size}/{source}", timeout=20) as response:
        data = response.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(BytesIO(data)) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
        image.thumbnail(bounds, Image.Resampling.LANCZOS)
        # Keep source metadata where available, including copyright notices.
        metadata = {
            key: image.info[key] for key in ("exif", "icc_profile", "comment", "xmp")
            if image.info.get(key)
        }
        with NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as temp:
            temporary_path = Path(temp.name)
        try:
            image.save(temporary_path, format="JPEG", quality=82, optimize=True, **metadata)
            temporary_path.replace(target)
        finally:
            temporary_path.unlink(missing_ok=True)
    return 1


class Command(BaseCommand):
    help = "Load the MovieSpace educational catalog and cache its TMDB images locally."

    def handle(self, *args, **options):
        manifest = json.loads(IMAGE_MANIFEST.read_text(encoding="utf-8"))
        jobs = []
        avatars = {}
        posters = {}
        galleries = {}

        for name, source in manifest["actors"].items():
            avatar = media_name("actors/avatars", slugify(name))
            avatars[name] = avatar
            jobs.append((avatar, source["image"], "w500", (360, 480)))

        for slug, sources in manifest["movies"].items():
            poster, *backdrops = sources
            posters[slug] = media_name("movies/posters", slug)
            jobs.append((posters[slug], poster, "w500", (480, 720)))
            galleries[slug] = []
            for index, source in enumerate(backdrops, start=1):
                gallery = media_name("movies/gallery", f"{slug}-{index}")
                galleries[slug].append(gallery)
                jobs.append((gallery, source, "w780", (780, 520)))

        # Complete media preparation before opening the database transaction.
        try:
            with ThreadPoolExecutor(max_workers=6) as pool:
                downloaded = sum(pool.map(save_image, jobs))
        except (OSError, URLError, ValueError) as error:
            raise CommandError(f"Could not prepare seed media. Rerun to resume. {error}") from error

        counts = dict(movies=0, actors=0, cast_links=0, gallery_images=0, demo_reviews=0)
        with transaction.atomic():
            actors = {}
            for name, bio in ACTOR_BIOS.items():
                actor = Actor.objects.filter(name__iexact=name).order_by("pk").first()
                if actor is None:
                    actor = Actor.objects.create(name=name, bio=bio, avatar=avatars[name])
                    counts["actors"] += 1
                actors[name] = actor

            for slug, title, year, category, rating, description, cast, reviews in MOVIES:
                movie = Movie.objects.filter(title__iexact=title, release_year=year).order_by("pk").first()
                if movie is None:
                    movie = Movie.objects.create(
                        title=title,
                        release_year=year,
                        category=category,
                        age_rating=rating,
                        description=description,
                        featured_image=posters[slug],
                    )
                    counts["movies"] += 1

                existing_cast = set(movie.cast.values_list("pk", flat=True))
                new_cast = [actors[name] for name in cast if actors[name].pk not in existing_cast]
                movie.cast.add(*new_cast)
                counts["cast_links"] += len(new_cast)

                for image in galleries[slug]:
                    if not movie.gallery.filter(image=image).exists():
                        MovieImage.objects.create(movie=movie, image=image)
                        counts["gallery_images"] += 1

                for index, (score, review) in enumerate(reviews, start=1):
                    text = f"[Demo review {index}] {review}"
                    if not movie.reviews.filter(text=text).exists():
                        Review.objects.create(movie=movie, text=text, score=score)
                        counts["demo_reviews"] += 1

        size = sum((settings.MEDIA_ROOT / name).stat().st_size for name, *_ in jobs)
        created = ", ".join(f"{count} {kind.replace('_', ' ')}" for kind, count in counts.items())
        self.stdout.write(self.style.SUCCESS(
            f"Added {created}. Downloaded {downloaded} images. "
            f"Seed media size is {size / 1_000_000:.2f} MB."
        ))
