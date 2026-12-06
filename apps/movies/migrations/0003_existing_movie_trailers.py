from django.db import migrations


TRAILERS = {
    ("Oppenheimer", 2023): "bK6ldnjE3Y0",
    ("Get Out", 2017): "sRfnevzM9kQ",
    ("The Martian", 2015): "ej3ioOneTy8",
    ("Interstellar", 2014): "2LqzF5WauAw",
    ("Inception", 2010): "Qwe6qXFTdgc",
    ("The Dark Knight", 2008): "_PZpmTj1Q8Q",
    ("The Prestige", 2006): "IK4ExT-KZUM",
    ("Catch Me If You Can", 2002): "71rDQ7z4eFg",
    ("Gladiator", 2000): "TcYIqlBihW4",
    ("Titanic", 1997): "I7c1etV7D7g",
    ("Toy Story", 1995): "CxwTLktovTU",
    ("Groundhog Day", 1993): "86jI-u2zp7s",
}


def populate_trailers(apps, schema_editor):
    movies = apps.get_model("movies", "Movie").objects.using(schema_editor.connection.alias)
    for (title, year), video_id in TRAILERS.items():
        movies.filter(title=title, release_year=year, trailer_url="").update(
            trailer_url=f"https://www.youtube.com/watch?v={video_id}"
        )


class Migration(migrations.Migration):
    dependencies = [("movies", "0002_movie_trailer_url")]

    operations = [migrations.RunPython(populate_trailers, migrations.RunPython.noop)]

