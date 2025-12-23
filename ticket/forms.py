from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile

class UserRegisterForm(UserCreationForm):
    email = forms.EmailField()
    mobile_no = forms.CharField(max_length=15)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'mobile_no', 'password1', 'password2']

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['mobile_no', 'address', 'profile_pic']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }
        