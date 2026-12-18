import random

import fitz  # PyMuPDF
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.job_seekers.models import JobSeekerProfile, JobSeekerSkill, Skill

User = get_user_model()

DEFAULT_PASSWORD = 'JobSeeker@2026!'

FIRST_NAMES = [
    # Indian
    'Aarav', 'Vivaan', 'Aditya', 'Vihaan', 'Arjun', 'Reyansh', 'Krishna', 'Ishaan',
    'Rohan', 'Karan', 'Nikhil', 'Rahul', 'Aryan', 'Dhruv', 'Kabir', 'Aarush',
    'Yash', 'Siddharth', 'Varun', 'Aniket', 'Ananya', 'Diya', 'Saanvi', 'Aadhya',
    'Kavya', 'Priya', 'Neha', 'Pooja', 'Sneha', 'Meera', 'Riya', 'Isha',
    'Ritika', 'Anjali', 'Divya', 'Shreya', 'Tanvi', 'Nisha', 'Pallavi', 'Swati',
    # Western
    'James', 'Michael', 'David', 'John', 'Robert', 'William', 'Daniel', 'Matthew',
    'Christopher', 'Andrew', 'Joseph', 'Ryan', 'Brandon', 'Justin',
    'Emily', 'Sarah', 'Jessica', 'Emma', 'Olivia', 'Sophia', 'Ava', 'Mia',
    'Amanda', 'Ashley', 'Elizabeth', 'Samantha', 'Rachel', 'Lauren', 'Nicole', 'Megan',
    # East Asian
    'Wei', 'Jun', 'Hiroshi', 'Yuki', 'Chen', 'Li', 'Min', 'Sang',
    'Jie', 'Feng', 'Akira', 'Kenji', 'Sakura', 'Haruto', 'Jin', 'Soo',
    'Hana', 'Mei', 'Ling', 'Tao',
    # Latin
    'Carlos', 'Miguel', 'Sofia', 'Valentina', 'Lucas', 'Mateo', 'Camila', 'Elena',
    'Diego', 'Javier', 'Fernando', 'Isabella', 'Gabriela', 'Andres', 'Ricardo',
    'Alejandro', 'Lucia', 'Paula', 'Marco', 'Rafael',
]

LAST_NAMES = [
    # Indian
    'Sharma', 'Verma', 'Gupta', 'Patel', 'Reddy', 'Iyer', 'Nair', 'Rao',
    'Kumar', 'Singh', 'Mehta', 'Joshi', 'Malhotra', 'Kapoor', 'Chatterjee', 'Bose',
    'Agarwal', 'Bhatt', 'Chopra', 'Desai', 'Ghosh', 'Jain', 'Khanna', 'Menon',
    'Pillai', 'Rastogi', 'Saxena', 'Trivedi', 'Yadav', 'Bhatia',
    # Western
    'Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis',
    'Wilson', 'Anderson', 'Taylor', 'Thomas', 'Moore', 'Martin', 'Lee', 'Walker',
    'Clark', 'Lewis', 'Young', 'Allen', 'King', 'Wright', 'Scott', 'Green',
    'Baker', 'Adams', 'Nelson', 'Hill', 'Campbell', 'Mitchell',
    # East Asian
    'Zhang', 'Wang', 'Liu', 'Tanaka', 'Suzuki', 'Kim', 'Park', 'Choi',
    'Huang', 'Yamamoto', 'Watanabe', 'Sato', 'Lin', 'Wu', 'Yang', 'Cho', 'Jung',
    # Latin
    'Rodriguez', 'Hernandez', 'Lopez', 'Gonzalez', 'Perez', 'Sanchez',
    'Ramirez', 'Torres', 'Flores', 'Rivera', 'Gomez', 'Diaz', 'Cruz', 'Morales',
    'Ortiz', 'Reyes',
]

LOCATIONS = [
    'Bangalore, India', 'Hyderabad, India', 'Pune, India', 'Chennai, India',
    'Mumbai, India', 'Delhi NCR, India', 'Gurugram, India', 'Noida, India',
    'Kolkata, India', 'Ahmedabad, India', 'Remote', 'New York, USA',
    'San Francisco, USA', 'Seattle, USA', 'London, UK', 'Singapore',
    'Toronto, Canada', 'Berlin, Germany', 'Dublin, Ireland', 'Sydney, Australia',
]

QUALIFICATIONS = [
    "B.Tech in Computer Science", "B.E. in Information Technology",
    "M.Tech in Computer Science", "Master of Computer Applications (MCA)",
    "B.Sc in Computer Science", "M.S. in Computer Science",
    "MBA in Information Technology", "B.Tech in Electronics and Communication",
    "Diploma in Computer Engineering", "PhD in Computer Science",
    "B.E. in Computer Engineering", "M.Tech in Data Science",
]

COMPANIES = [
    'TechCorp', 'InnovateSoft', 'Global Systems Inc', 'DataWave Technologies',
    'CloudNine Solutions', 'NextGen Analytics', 'ByteForge Labs', 'Quantum Software',
    'Apex Digital', 'BluePeak Technologies', 'Skyline IT Services', 'Vertex Solutions',
    'Pinnacle Systems', 'Horizon Tech', 'CoreLogic Software', 'Nimbus Cloud',
    'Fusion Analytics', 'Redwood Systems', 'Silverline Technologies', 'Anchor Digital',
]

SKILL_POOL = [
    # Languages
    'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'Go', 'Ruby', 'PHP', 'Kotlin', 'Swift', 'Rust',
    # Web / backend frameworks
    'Django', 'Flask', 'FastAPI', 'Spring Boot', 'Node.js', 'Express.js', 'React', 'Angular', 'Vue.js', '.NET Core',
    # Databases
    'MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Oracle DB', 'SQL Server', 'Cassandra', 'DynamoDB',
    # Cloud / DevOps
    'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Terraform', 'Jenkins', 'CI/CD', 'Ansible', 'Git',
    # Data / ML
    'Machine Learning', 'Deep Learning', 'TensorFlow', 'PyTorch', 'Pandas', 'NumPy',
    'Data Analysis', 'Natural Language Processing', 'Computer Vision', 'Data Engineering',
    # Mobile
    'Android', 'iOS', 'React Native', 'Flutter',
    # QA
    'Selenium', 'JUnit', 'PyTest', 'Manual Testing', 'Automation Testing',
    # Other
    'REST APIs', 'GraphQL', 'Microservices', 'Agile', 'Scrum', 'System Design', 'Project Management',
]

PROJECT_TYPES = [
    'Payments Platform', 'Customer Portal', 'Internal Analytics Dashboard', 'Inventory Management System',
    'Recommendation Engine', 'Fraud Detection System', 'Mobile Banking App', 'CI/CD Pipeline Overhaul',
    'Microservices Migration', 'Real-time Notification Service', 'E-commerce Checkout Flow',
    'Data Warehouse Migration', 'Chatbot Assistant', 'API Gateway', 'Search Service', 'Order Management System',
]


def _proficiency_for(years):
    if years < 1:
        return JobSeekerSkill.Proficiency.BEGINNER
    if years < 3:
        return JobSeekerSkill.Proficiency.INTERMEDIATE
    if years < 6:
        return JobSeekerSkill.Proficiency.ADVANCED
    return JobSeekerSkill.Proficiency.EXPERT


def _title_for(years):
    if years < 5:
        return 'Software Engineer'
    if years < 9:
        return 'Senior Software Engineer'
    if years < 15:
        return 'Lead Software Engineer'
    return 'Principal Engineer'


def _build_resume_pdf(*, full_name, email, phone, location, experience, qualification, skill_names):
    num_jobs = min(5, max(1, round(experience / 3)))
    remaining_years = experience
    end_year = timezone.now().year
    job_lines = []
    for job_index in range(num_jobs):
        is_last_job = job_index == num_jobs - 1
        duration = remaining_years if is_last_job else remaining_years / (num_jobs - job_index)
        duration = max(1, round(duration))
        start_year = end_year - duration
        company = random.choice(COMPANIES)
        title = _title_for(experience - remaining_years + duration)
        projects_here = random.sample(PROJECT_TYPES, k=min(2, len(PROJECT_TYPES)))
        job_lines.append(
            f"{title}, {company} ({start_year}-{'Present' if job_index == 0 else end_year})\n"
            + '\n'.join(f'- Contributed to {p}' for p in projects_here)
        )
        end_year = start_year
        remaining_years -= duration
        if remaining_years <= 0:
            break

    resume_text = f"""{full_name}
Email: {email}
Phone: {phone}
Location: {location}

Summary:
Experienced professional with {experience} years of experience across {skill_names[0] if skill_names else 'software engineering'} and related technologies.

Experience:
{chr(10).join(job_lines)}

Education:
{qualification}

Skills: {', '.join(skill_names)}
"""

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), resume_text, fontsize=10)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class Command(BaseCommand):
    help = 'Seed synthetic job seeker accounts with profiles, skills, and generated PDF resumes (no OpenAI calls).'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=500, help='Number of job seeker accounts to create.')
        parser.add_argument('--password', type=str, default=DEFAULT_PASSWORD, help='Password to set on all seeded accounts.')

    def handle(self, *args, **options):
        count = options['count']
        password = options['password']

        # Pre-create every pool skill once, up front, to avoid repeated lookups in the loop.
        skill_objects = {}
        for name in SKILL_POOL:
            skill, _ = Skill.objects.get_or_create(name__iexact=name, defaults={'name': name})
            skill_objects[name] = skill

        created = 0
        skipped = 0

        for i in range(1, count + 1):
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            username = f'{first_name.lower()}.{last_name.lower()}{i:04d}'
            email = f'{username}@example.com'

            if User.objects.filter(username=username).exists():
                skipped += 1
                continue

            experience = round(random.uniform(1, 25) * 2) / 2  # nearest 0.5 year
            projects_count = min(35, random.randint(max(1, int(experience)), max(2, int(experience * 1.6) + 2)))
            location = random.choice(LOCATIONS)
            qualification = random.choice(QUALIFICATIONS)
            phone = f'+91-{random.randint(7000000000, 9999999999)}'
            profile_status = (
                JobSeekerProfile.ProfileStatus.OPEN_TO_CHANGE
                if random.random() < 0.8
                else JobSeekerProfile.ProfileStatus.WORKING
            )

            num_skills = random.randint(5, 15)
            skill_names = random.sample(SKILL_POOL, k=num_skills)

            raw_extracted_data = {
                'first_name': first_name,
                'last_name': last_name,
                'contact_number': phone,
                'email_id': email,
                'total_experience': experience,
                'projects_count': projects_count,
                'current_location': location,
                'qualification': qualification,
                'skills': skill_names,
            }

            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    role=User.Role.JOB_SEEKER,
                    phone=phone,
                )

                profile = JobSeekerProfile.objects.create(
                    user=user,
                    first_name=first_name,
                    last_name=last_name,
                    contact_number=phone,
                    email_id=email,
                    total_experience=experience,
                    projects_count=projects_count,
                    current_location=location,
                    qualification=qualification,
                    profile_status=profile_status,
                    status=JobSeekerProfile.Status.ACTIVE,
                    extraction_status=JobSeekerProfile.ExtractionStatus.SUCCESS,
                    resume_uploaded_at=timezone.now(),
                    raw_extracted_data=raw_extracted_data,
                )

                for skill_name in skill_names:
                    years = min(experience, round(random.uniform(0.5, experience) * 2) / 2)
                    JobSeekerSkill.objects.create(
                        profile=profile,
                        skill=skill_objects[skill_name],
                        proficiency_level=_proficiency_for(years),
                        years_of_experience=years,
                    )

                pdf_bytes = _build_resume_pdf(
                    full_name=f'{first_name} {last_name}',
                    email=email,
                    phone=phone,
                    location=location,
                    experience=experience,
                    qualification=qualification,
                    skill_names=skill_names,
                )
                profile.resume_file.save(f'{username}_resume.pdf', ContentFile(pdf_bytes), save=True)

            created += 1
            if created % 50 == 0:
                self.stdout.write(f'Created {created}/{count}...')

        self.stdout.write(self.style.SUCCESS(
            f'Done. Created {created} job seekers (skipped {skipped} username collisions). '
            f'Password for all seeded accounts: {password}'
        ))
