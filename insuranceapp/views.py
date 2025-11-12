from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from .models import AgentProfile, Campaign, Client
import random
from django.conf import settings
import re
from django.db.models import Q

# -------------------------
# Common validation helpers
# -------------------------
def is_valid_phone(phone):
    return re.fullmatch(r'\d{10}', phone)

def is_valid_aadhar(aadhar):
    return re.fullmatch(r'\d{12}', aadhar)

def is_valid_pan(pan):
    return re.fullmatch(r'[A-Z]{5}[0-9]{4}[A-Z]', pan)

# -------------------------
# Public Views
# -------------------------
def landing(request):
    return render(request, 'landing.html')

def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            if hasattr(user, 'agentprofile'):
                return redirect('agent_dashboard')
            return redirect('admin_dashboard')
        messages.error(request, 'Invalid credentials')
    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    return redirect('login')

# -------------------------
# Admin Views
# -------------------------
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required, user_passes_test

def is_admin(user):
    return user.is_superuser

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    context = {
        'agents_count':    AgentProfile.objects.count(),
        'campaigns_count': Campaign.objects.count(),
        'clients_count':   Client.objects.count(),
    }
    return render(request, 'admin_dashboard.html', context)


@login_required
@user_passes_test(is_admin)
def add_agent(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()  # ← added
        profile_pic = request.FILES.get('profile_pic')

        errors = {}

        # Validations
        if not first_name:
            errors[''] = 'First name required'
        if not last_name:
            errors[''] = 'Last name required'
        if not username:
            errors[''] = 'Username required'
        else:
            if User.objects.filter(username=username).exists():
                errors[''] = 'Username already taken'
        if not email:
            errors[''] = 'Email required'
        else:
            if not email.endswith('.com'):
                errors[''] = 'Email must end with .com'
            elif User.objects.filter(email=email).exists():
                errors[''] = 'Email already registered'
        if not phone or len(phone) != 10 or not phone.isdigit():
            errors[''] = 'Phone must be 10 digits'
        elif AgentProfile.objects.filter(phone=phone).exists():
            errors[''] = 'Phone number already registered'
        

        if errors:
            for field, msg in errors.items():
                messages.warning(request, f"{field} {msg}")
            return render(request, 'add_agent.html')
        

        # Create user and agent profile
        password = str(random.randint(100000, 999999))
        user = User.objects.create_user(username=username, email=email, first_name=first_name, last_name=last_name)
        user.set_password(password)
        user.save()

        AgentProfile.objects.create(user=user, phone=phone, address=address, profile_pic=profile_pic)

        # Send email to agent
        send_mail(
            'Welcome to TrustEase - Agent Registration Successful',
    f'''Hello {first_name},

Congratulations! Your registration as an agent on TrustEase has been successfully completed.

Here are your login credentials:
Username: {username}
Password: {password}


We strongly recommend that you log in and change your password immediately for security purposes.

About TrustEase:
TrustEase is a reliable and secure insurance platform designed to help agents connect with clients, manage policies, and grow their business efficiently.

If you have any questions or need assistance, feel free to contact our support team.

Thank you for joining TrustEase!
The TrustEase Team
''',
    'admin@example.com', 
    [email],
    fail_silently=True,
        )

        messages.success(request, f'Agent {username} added successfully and email sent.')
        return redirect('view_agents')

    return render(request, 'add_agent.html')

@login_required
@user_passes_test(is_admin)
def view_agents(request):
    agents = AgentProfile.objects.select_related('user').all()
    return render(request, 'view_agents.html', {'agents': agents})



@login_required
@user_passes_test(is_admin)
def edit_agent(request, agent_id):
    agent = get_object_or_404(AgentProfile, id=agent_id)
    user = agent.user

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        profile_pic = request.FILES.get('profile_pic')

        errors = {}

        # Validations
        if not first_name:
            errors[''] = 'First name required'
        if not last_name:
            errors[''] = 'Last name required'
        if not username:
            errors[''] = 'Username required'
        else:
            if User.objects.filter(username=username).exclude(id=user.id).exists():
                errors[''] = 'Username already taken'
        if not email:
            errors[''] = 'Email required'
        else:
            if not email.endswith('.com'):
                errors[''] = 'Email must end with .com'
            elif User.objects.filter(email=email).exclude(id=user.id).exists():
                errors[''] = 'Email already registered'
        if not phone or len(phone) != 10 or not phone.isdigit():
            errors[''] = 'Phone must be 10 digits'
        elif AgentProfile.objects.filter(phone=phone).exclude(id=agent.id).exists():
            errors[''] = 'Phone number already registered'


        if errors:
            for field, msg in errors.items():
                messages.warning(request, f"{field} {msg}")
            return render(request, 'edit_agent.html', {'agent': agent})

        # Update user info
        user.first_name = first_name
        user.last_name = last_name
        user.username = username
        user.email = email
        user.save()

        # Update agent profile info
        agent.phone = phone
        agent.address = address
        if profile_pic:
            agent.profile_pic = profile_pic
        agent.save()

        messages.success(request, f'Agent {username} updated successfully.')  # Success
        return redirect('view_agents')

    return render(request, 'edit_agent.html', {'agent': agent})

@login_required
@user_passes_test(is_admin)
def delete_agent(request, agent_id):
    agent = get_object_or_404(AgentProfile, id=agent_id)
    user = agent.user
    agent.delete()
    user.delete()
    messages.success(request, 'Agent deleted successfully.')
    return redirect('view_agents')
@login_required
@user_passes_test(is_admin)
def view_campaigns(request):
    campaigns = Campaign.objects.select_related('agent__user').all()
    return render(request, 'view_campaigns.html', {'campaigns': campaigns})

@login_required
@user_passes_test(is_admin)
def add_campaign(request):
    agents = AgentProfile.objects.all()

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        place = request.POST.get('place', '').strip()
        date = request.POST.get('date', '').strip()
        time = request.POST.get('time', '').strip()
        image = request.FILES.get('image')
        agent_id = request.POST.get('agent', '').strip()

        errors = {}

        if not name:
            errors['name'] = 'Campaign name required'
        else:
            if Campaign.objects.filter(name__iexact=name, place__iexact=place).exists():
                errors[''] = 'A campaign with this name already exists at this place'
            elif Campaign.objects.filter(name__iexact=name).exists():
                name = f"{name}-{place.lower().replace(' ', '-')}"
        if not description:
            errors['description'] = 'Description required'
        if not place:
            errors['place'] = 'Place required'
        if not date:
            errors['date'] = 'Date required'
        if not time:
            errors['time'] = 'Time required'
        if not image:
            errors['image'] = 'Image required'
        if not agent_id:
            errors['agent'] = 'Agent selection required'
        else:
            try:
                agent = AgentProfile.objects.get(id=agent_id)
            except AgentProfile.DoesNotExist:
                errors['agent'] = 'Selected agent does not exist'

        if errors:
            for field, msg in errors.items():
                messages.warning(request, f"{field} {msg}")
            return render(request, 'add_campaign.html', {'agents': agents})

        # Save campaign
        Campaign.objects.create(
            name=name,
            description=description,
            place=place,
            date=date,
            time=time,
            image=image,
            agent=agent,
        )
        messages.success(request, 'Campaign added successfully.')
        return redirect('view_campaigns')

    return render(request, 'add_campaign.html', {'agents': agents})



@login_required
@user_passes_test(is_admin)
def edit_campaign(request, campaign_id):
    campaign = get_object_or_404(Campaign, id=campaign_id)
    agents = AgentProfile.objects.all()

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        place = request.POST.get('place', '').strip()
        date = request.POST.get('date', '').strip()
        time = request.POST.get('time', '').strip()
        agent_id = request.POST.get('agent', '').strip()
        image = request.FILES.get('image')

        errors = {}

        if not name:
            errors['name'] = 'Campaign name required'
        else:
            if Campaign.objects.exclude(id=campaign.id).filter(name__iexact=name, place__iexact=place).exists():
                errors[''] = 'A campaign with this name already exists at this place'
            elif Campaign.objects.exclude(id=campaign.id).filter(name__iexact=name).exists():
                name = f"{name}-{place.lower().replace(' ', '-')}"
        if not description:
            errors['description'] = 'Description required'
        if not place:
            errors['place'] = 'Place required'
        if not date:
            errors['date'] = 'Date required'
        if not time:
            errors['time'] = 'Time required'
        if not agent_id:
            errors['agent'] = 'Agent selection required'
        else:
            try:
                agent = AgentProfile.objects.get(id=agent_id)
            except AgentProfile.DoesNotExist:
                errors['agent'] = 'Selected agent does not exist'

        if errors:
            for field, msg in errors.items():
                messages.warning(request, f"{field} {msg}")
            return render(request, 'edit_campaign.html', {'campaign': campaign, 'agents': agents})

        campaign.name = name
        campaign.description = description
        campaign.place = place
        campaign.date = date
        campaign.time = time
        campaign.agent = agent
        if image:
            campaign.image = image
        campaign.save()

        messages.success(request, 'Campaign updated successfully.')
        return redirect('view_campaigns')

    return render(request, 'edit_campaign.html', {'campaign': campaign, 'agents': agents})

@login_required
@user_passes_test(is_admin)
def delete_campaign(request, campaign_id):
    campaign = get_object_or_404(Campaign, id=campaign_id)
    campaign.delete()
    messages.success(request, 'Campaign deleted successfully.')
    return redirect('view_campaigns')
@login_required
@user_passes_test(is_admin)
def admin_view_clients(request):
    clients = Client.objects.select_related(
        'campaign', 'campaign__agent__user'
    )
    return render(request, 'admin_view_clients.html', {'clients': clients})

# ---------------- Agent version ----------------
@login_required
def agent_view_clients(request):
    try:
        agent = request.user.agentprofile          # safer than .get()
    except AgentProfile.DoesNotExist:
        messages.error(request, "You are not registered as an agent.")
        return redirect('agent_dashboard')

    clients = Client.objects.filter(campaign__agent=agent)
    return render(request, 'agent_view_clients.html', {'clients': clients})

@login_required
def logout(request):
    auth_logout(request)
    return redirect('login')

from django.contrib.auth import update_session_auth_hash
from django.http import JsonResponse

# ---------------------- Agent Dashboard ----------------------
@login_required
def agent_dashboard(request):
    return render(request, 'agent_dashboard.html')

@login_required
def assigned_campaigns(request):
    agent = AgentProfile.objects.get(user=request.user)
    campaigns = Campaign.objects.filter(agent=agent)
    return render(request, 'assigned_campaigns.html', {'campaigns': campaigns})

# ---------------------- Add Client ----------------------





def str_to_bool(val):
    return str(val).lower() in ['true', '1', 'yes', 'on']

@login_required
def add_client(request, campaign_id):
    campaign = get_object_or_404(Campaign, id=campaign_id)

    if request.method == "POST":
        data = request.POST
        # Trim inputs once
        first_name = data.get("first_name", "").strip()
        last_name = data.get("last_name", "").strip()
        email = data.get("email", "").strip()
        phone = data.get("phone", "").strip()
        aadhar = data.get("aadhar", "").strip()
        pan = data.get("pan", "").strip()
        prev_number = data.get("prev_number", "").strip()

        # Check uniqueness per campaign before creating
        errors = {}

        if Client.objects.filter(campaign=campaign, email=email).exists():
            errors[''] = "Email already exists in this campaign."
        if aadhar and Client.objects.filter(campaign=campaign, aadhar=aadhar).exists():
            errors[''] = "Aadhar already exists in this campaign."
        if pan and Client.objects.filter(campaign=campaign, pan=pan).exists():
            errors[''] = "PAN already exists in this campaign."
        if prev_number and Client.objects.filter(campaign=campaign, prev_number=prev_number).exists():
            errors[''] = "Previous insurance number already exists in this campaign."
        if phone and Client.objects.filter(campaign=campaign, phone=phone).exists():
            errors[''] = "Phone number already exists in this campaign."

        if errors:
            for field, msg in errors.items():
                messages.warning(request, f"{field} {msg}")
            return render(request, "add_client.html", {"campaign": campaign})

        try:
            client = Client.objects.create(
                campaign=campaign,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                age=int(data.get("age", 0)),
                dob=data.get("dob"),
                gender=data.get("gender", ""),
                aadhar=aadhar,
                pan=pan,
                qualification=data.get("qualification", ""),
                job=data.get("job", ""),
                address=data.get("address", ""),
                pincode=data.get("pincode", ""),
                annual_income=data.get("annual_income") or None,
                marital_status=data.get("marital_status", ""),
                heard_about=data.get("heard_about", ""),
                children=int(data.get("children", 0)) if data.get("children_radio") == "yes" else 0,
                existing_policy=str_to_bool(data.get("existing_policy")),
                previous_insurance=str_to_bool(data.get("previous_insurance")),
                visited_policy=data.get("visited_policy", ""),
                willing_purchase=str_to_bool(data.get("willing_purchase")),
                willing_switch=str_to_bool(data.get("willing_switch")),
                share_previous=str_to_bool(data.get("share_previous")),
                prev_number=prev_number,
                prev_name=data.get("prev_name", ""),
                prev_claimed=data.get("prev_claimed", ""),
                service_satisfaction=data.get("service_satisfaction", ""),
                claim_satisfaction=data.get("claim_satisfaction", ""),
                preferences=data.get("preferences", ""),
                agent_note=data.get("agent_note", "")
            )
            subject = "Welcome to Our Insurance Campaign"
            message = (
                f"Dear {client.first_name} {client.last_name},\n\n"
                f"You have been successfully added to the campaign '{campaign.name}'.\n"
                "Our agent will contact you soon regarding your insurance needs.\n\n"
                "Thank you for choosing us!\n"
                "Best Regards,\n"
                "Your Insurance Team"
            )
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [client.email],
                fail_silently=False,
            )

            messages.success(request, "Client added successfully.")
            return redirect("agent_view_clients")
        except Exception as e:
            messages.warning(request, f"Error: {str(e)}")

    return render(request, "add_client.html", {"campaign": campaign})


@login_required
def edit_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    campaign = client.campaign

    if request.method == "POST":
        data = request.POST
        first_name = data.get("first_name", "").strip()
        last_name = data.get("last_name", "").strip()
        email = data.get("email", "").strip()
        phone = data.get("phone", "").strip()
        aadhar = data.get("aadhar", "").strip()
        pan = data.get("pan", "").strip()
        prev_number = data.get("prev_number", "").strip()

        # Validate uniqueness per campaign excluding current client
        errors = {}

        if Client.objects.filter(campaign=campaign, email=email).exclude(id=client.id).exists():
            errors[''] = "Email already exists in this campaign."
        if aadhar and Client.objects.filter(campaign=campaign, aadhar=aadhar).exclude(id=client.id).exists():
            errors[''] = "Aadhar already exists in this campaign."
        if pan and Client.objects.filter(campaign=campaign, pan=pan).exclude(id=client.id).exists():
            errors[''] = "PAN already exists in this campaign."
        if prev_number and Client.objects.filter(campaign=campaign, prev_number=prev_number).exclude(id=client.id).exists():
            errors[''] = "Previous insurance number already exists in this campaign."
        if phone and Client.objects.filter(campaign=campaign, phone=phone).exclude(id=client.id).exists():
            errors[''] = "Phone number already exists in this campaign."

        if errors:
            for field, msg in errors.items():
                messages.warning(request, f"{field} {msg}")
            return render(request, "edit_client.html", {"client": client})

        try:
            client.first_name = first_name
            client.last_name = last_name
            client.email = email
            client.phone = phone
            client.age = int(data.get("age", 0))
            client.dob = data.get("dob")
            client.gender = data.get("gender", "")
            client.aadhar = aadhar
            client.pan = pan
            client.qualification = data.get("qualification", "")
            client.job = data.get("job", "")
            client.address = data.get("address", "")
            client.pincode = data.get("pincode", "")
            client.annual_income = data.get("annual_income") or None
            client.marital_status = data.get("marital_status", "")
            client.heard_about = data.get("heard_about", "")

            has_children = request.POST.get("has_children", "")
            if has_children == "yes":
                client.children = int(request.POST.get("children", 0))
            else:
                client.children = 0



            client.existing_policy = str_to_bool(data.get("existing_policy"))
            client.previous_insurance = str_to_bool(data.get("previous_insurance"))
            client.willing_purchase = str_to_bool(data.get("willing_purchase"))
            client.willing_switch = str_to_bool(data.get("willing_switch"))
            client.share_previous = str_to_bool(data.get("share_previous"))

            client.visited_policy = data.get("visited_policy", "")
            client.prev_number = prev_number
            client.prev_name = data.get("prev_name", "")
            client.prev_claimed = data.get("prev_claimed", "")
            client.service_satisfaction = data.get("service_satisfaction", "")
            client.claim_satisfaction = data.get("claim_satisfaction", "")
            client.preferences = data.get("preferences", "")
            client.agent_note = data.get("agent_note", "")

            client.save()
            messages.success(request, "Client updated successfully.")
            return redirect("view_client_details", client_id=client.id)

        except Exception as e:
            messages.error(request, f"Error: {str(e)}")

    return render(request, "edit_client.html", {"client": client})

# === AJAX Email Validator ===
@login_required
def validate_client_email(request):
    email = request.GET.get("email")
    campaign_id = request.GET.get("campaign_id")

    exists = Client.objects.filter(email=email, campaign_id=campaign_id).exists()
    return JsonResponse({"valid": not exists})




@login_required
def view_client_details(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    return render(request, 'view_client_details.html', {'client': client})

# ---------------------- Delete Client ----------------------
@login_required
def delete_client(request, pk):
    client = get_object_or_404(Client, pk=pk)
    client.delete()
    messages.warning(request, "Client deleted successfully.")
    return redirect('agent_view_clients')

# ---------------------- View Profile ----------------------
@login_required
def view_profile(request):
    agent = AgentProfile.objects.get(user=request.user)
    return render(request, 'agent_profile.html', {'agent': agent})

# ---------------------- Edit Profile ----------------------
@login_required
def edit_profile(request):
    user = request.user
    agent = user.agentprofile

    if request.method == "POST":
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()

        # Username uniqueness check
        if User.objects.exclude(pk=user.pk).filter(username=username).exists():
            messages.warning(request, "Username already exists. Please choose a different one.")
            return redirect('edit_profile')

        # Email uniqueness check
        if User.objects.exclude(pk=user.pk).filter(email=email).exists():
            messages.warning(request, "Email already exists. Please choose a different one.")
            return redirect('edit_profile')

        # Phone uniqueness check (exclude self)
        if AgentProfile.objects.exclude(pk=agent.pk).filter(phone=phone).exists():
            messages.warning(request, "Phone number already exists. Please enter a different one.")
            return redirect('edit_profile')

        # Save changes
        user.first_name = first_name
        user.last_name = last_name
        user.username = username
        user.email = email
        agent.phone = phone
        agent.address = address

        if 'profile_pic' in request.FILES:
            agent.profile_pic = request.FILES['profile_pic']

        user.save()
        agent.save()

        messages.success(request, "Profile updated successfully.")
        return redirect('view_profile')

    context = {
        'user': user,
        'agent': agent,
    }
    return render(request, 'edit_profile.html', context)

# ---------------------- Reset Password ----------------------


@login_required
def reset_password(request):
    if request.method == 'POST':
        current = request.POST.get('current_password')
        new     = request.POST.get('new_password')
        confirm = request.POST.get('confirm_password')

        # Validate current password
        if not request.user.check_password(current):
            messages.warning(request, "Current password is incorrect.")
            return redirect('reset_password')

        # Check if new passwords match
        if new != confirm:
            messages.error(request, "New passwords do not match.")
            return redirect('reset_password')

        # Validate password strength
        if (
            len(new) < 5 or
            not re.search(r'[A-Z]', new) or
            not re.search(r'[a-z]', new) or
            not re.search(r'\d', new) or
            not re.search(r'[^A-Za-z0-9]', new)
        ):
            messages.error(
                request,
                "Password must be at least 5 characters and include uppercase, lowercase, number, and special character."
            )
            return redirect('reset_password')

        # Set the new password and keep user logged in
        request.user.set_password(new)
        request.user.save()
        update_session_auth_hash(request, request.user)

        # ✅ Send email after password reset
        subject = 'Your password has been changed'
        message = f'Hello {request.user.first_name},\n\nYour password was successfully changed.\n\nIf this wasn’t you, please contact support immediately.'
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [request.user.email]

        try:
            send_mail(subject, message, from_email, recipient_list)
        except Exception as e:
            print(f"Email sending failed: {e}")  # Optional: log the error

        messages.success(request, "Password changed successfully. A confirmation email has been sent.")
        return redirect('login')

    return render(request, 'reset_password.html')

def check_email(request):
    email = request.GET.get("email")
    client_id = request.GET.get("client_id")

    if email:
        qs = Client.objects.filter(email=email)
        if client_id:
            qs = qs.exclude(id=client_id)
        return JsonResponse({'exists': qs.exists()})
    return JsonResponse({'exists': False})


def client_detail(request, pk):
    client = get_object_or_404(Client, pk=pk)
    return render(request, 'admin_client_detail.html', {'client': client})