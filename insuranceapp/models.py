from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q


class AgentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=10)
    address = models.TextField(blank=True)  # ← Add this line
    profile_pic = models.ImageField(upload_to='agents/', blank=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Campaign(models.Model):
    name= models.CharField(max_length=100, unique=True)
    description = models.TextField()
    place= models.CharField(max_length=120)
    date= models.DateField()
    time= models.TimeField()
    image= models.ImageField(upload_to='campaigns/')
    agent= models.ForeignKey(AgentProfile, on_delete=models.CASCADE,
                                    related_name='campaigns')

    def __str__(self):
        return self.name
    
class Client(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='clients')

    # Basic Info
    first_name = models.CharField(max_length=50)
    last_name  = models.CharField(max_length=50)
    email      = models.EmailField()
    phone      = models.CharField(max_length=10)
    age        = models.PositiveIntegerField()
    dob        = models.DateField()
    gender     = models.CharField(max_length=10, choices=[('M', 'Male'), ('F', 'Female'), ('O', 'Other')])
    aadhar     = models.CharField(max_length=12)
    pan        = models.CharField(max_length=10)
    qualification = models.CharField(max_length=100, blank=True)
    job        = models.CharField(max_length=100, blank=True)
    address    = models.TextField(blank=True)
    pincode    = models.CharField(max_length=6)
    annual_income = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    # Additional Info
    marital_status = models.CharField(max_length=20, blank=True)
    heard_about = models.CharField(max_length=100, blank=True)
    children = models.IntegerField(default=0)

    # Insurance Markup
    existing_policy = models.BooleanField(default=False)
    previous_insurance = models.BooleanField(default=False)
    visited_policy = models.CharField(max_length=100, blank=True)
    willing_purchase = models.BooleanField(default=False)
    willing_switch = models.BooleanField(default=False)
    share_previous = models.BooleanField(default=False)
    prev_number = models.CharField(max_length=15, blank=True)
    prev_name = models.CharField(max_length=100, blank=True)
    prev_claimed = models.CharField(max_length=10, blank=True)

    # Feedback & Summary
    service_satisfaction = models.TextField(blank=True)
    claim_satisfaction = models.TextField(blank=True)
    preferences = models.TextField(blank=True)
    agent_note = models.TextField(blank=True)

    class Meta:
        constraints = [
        models.UniqueConstraint(fields=['campaign', 'email'], name='unique_campaign_email'),
        models.UniqueConstraint(fields=['campaign', 'aadhar'], name='unique_campaign_aadhar'),
        models.UniqueConstraint(fields=['campaign', 'pan'], name='unique_campaign_pan'),
        models.UniqueConstraint(fields=['campaign', 'phone'], name='unique_campaign_phone'),
        models.UniqueConstraint(fields=['campaign', 'prev_number'],condition=Q(prev_number__gt=''),name='unique_campaign_prevnumber'),
    ]


    def __str__(self):
        return f'{self.first_name} {self.last_name}'
