from django import forms
from .models import Actor


class ActorForm(forms.ModelForm):

    class Meta:
        model = Actor

        fields = [
            "name",
            "bio",
            "avatar",
        ]

        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "Enter actor name",
                "class": "form-control",
            }),

            "bio": forms.Textarea(attrs={
                "placeholder": "Write a short biography...",
                "rows": 5,
                "class": "form-control",
            }),

            "avatar": forms.ClearableFileInput(attrs={
                "accept": "image/*",
                "class": "form-control",
            }),
        }