from django import forms
from .models import Movie, Review, MovieImage


class MovieForm(forms.ModelForm):

    class Meta:
        model = Movie

        fields = [
            "title",
            "description",
            "release_year",
            "category",
            "age_rating",
            "cast",
            "featured_image",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Enter movie title",
                "class": "form-control",
            }),

            "description": forms.Textarea(attrs={
                "placeholder": "Write the movie description...",
                "rows": 5,
                "class": "form-control",
            }),

            "release_year": forms.NumberInput(attrs={
                "min": 1888,
                "placeholder": "2026",
                "class": "form-control",
            }),

            "category": forms.Select(attrs={
                "class": "form-control",
            }),

            "age_rating": forms.Select(attrs={
                "class": "form-control",
            }),

            "cast": forms.CheckboxSelectMultiple(attrs={
                "class": "cast-options",
            }),

            "featured_image": forms.ClearableFileInput(attrs={
                "accept": "image/*",
                "class": "form-control",
            }),
        }


class ReviewForm(forms.ModelForm):

    class Meta:
        model = Review

        fields = [
            "text",
            "score",
        ]

        widgets = {
            "text": forms.Textarea(attrs={
                "placeholder": "Share your thoughts about this movie...",
                "rows": 4,
                "class": "form-control",
            }),

            "score": forms.RadioSelect(attrs={
                "class": "rating-options",
            }),
        }


class MovieImageForm(forms.ModelForm):

    class Meta:
        model = MovieImage

        fields = [
            "image",
        ]

        widgets = {
            "image": forms.ClearableFileInput(attrs={
                "accept": "image/*",
                "class": "form-control",
            }),
        }