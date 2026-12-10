from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import (UserCreationForm, AuthenticationForm)
from .models import Profile


class RegisterForm(UserCreationForm):

    email = forms.EmailField(required=True)

    first_name = forms.CharField(
        max_length=150,
        required=True
    )

    last_name = forms.CharField(
        max_length=150,
        required=True
    )

    class Meta:
        model = User

        fields = [
            "first_name",
            "last_name",
            "username",
            "email",
            "password1",
            "password2",
        ]

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():

            field.widget.attrs.update({
                "class": "auth-input",
                "placeholder": field.label,
            })


class LoginForm(AuthenticationForm):

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["username"].widget.attrs.update({
            "class": "auth-input",
            "placeholder": "Username",
        })

        self.fields["password"].widget.attrs.update({
            "class": "auth-input",
            "placeholder": "Password",
        })


class UserUpdateForm(forms.ModelForm):

    email = forms.EmailField(required=True)

    class Meta:

        model = User

        fields = [
            "first_name",
            "last_name",
            "email",
        ]

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        for field in self.fields.values():

            field.widget.attrs.update({
                "class": "profile-input",
            })


class ProfileUpdateForm(forms.ModelForm):

    class Meta:

        model = Profile

        fields = [
            "avatar",
            "bio",
            "location",
            "favorite_genre",
        ]

        widgets = {

            "avatar": forms.FileInput(attrs={
                "accept": "image/*",
                "class": "profile-input",
                "id": "avatar-input",
            }),

            "bio": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "Tell us about yourself...",
                "maxlength": 500,
                "class": "profile-input",
            }),

            "location": forms.TextInput(attrs={
                "placeholder": "City, Country",
                "class": "profile-input",
            }),

            "favorite_genre": forms.Select(attrs={
                "class": "profile-input",
            }),

        }

    def clean_avatar(self):

        avatar = self.cleaned_data.get("avatar")

        if avatar and avatar.size > 5 * 1024 * 1024:

            raise forms.ValidationError(
                "Profile picture must be smaller than 5 MB."
            )

        return avatar