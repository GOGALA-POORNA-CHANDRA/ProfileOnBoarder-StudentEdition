import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.employers.models import EmployerProfile
from apps.job_seekers.models import Skill
from apps.jobs.models import JobPosting

User = get_user_model()

DEFAULT_PASSWORD = 'Employer@2026!'

COMPANY_NAMES = [
    'Nimbus Cloud Technologies', 'Vertex Data Systems', 'BluePeak Software Solutions',
    'Skyline Digital Ventures', 'Quantum Analytics Group', 'Horizon Financial Technologies',
    'CoreLogic Health Systems', 'Apex Manufacturing Corp', 'Silverline Retail Group',
    'Anchor Logistics Inc', 'Fusion Media Networks', 'Redwood Energy Solutions',
    'Pinnacle Real Estate Tech', 'NextGen EdTech', 'ByteForge Security Labs',
    'Global Systems Consulting', 'DataWave FinTech', 'Nimbus Telecom',
    'CloudNine Automotive', 'Zenith Insurance Technologies', 'Meridian Biotech Labs',
    'Ironclad Cybersecurity', 'Bright Path Consulting', 'Stellar Aerospace Systems',
    'Coastal Hospitality Group', 'Ridgeline Construction Tech', 'Emerald Agritech Solutions',
    'Falcon Defense Systems', 'Lighthouse Media Group', 'Cascade Water Technologies',
    'Summit Sports Analytics', 'Orbit Telecom Networks', 'Vanguard Legal Tech',
    'Beacon Health Analytics', 'Momentum Fitness Tech', 'Crestview Capital Partners',
    'Solstice Renewable Energy', 'Ember Gaming Studios', 'Cobalt Robotics Inc',
    'Juniper Grove Networks', 'Meadowbrook Insurance Group', 'Starlight Media Productions',
    'Ashford Wealth Management', 'Brightwave Telecom', 'Trailblazer Logistics Co',
    'Everest Cloud Systems', 'Hillcrest Retail Ventures', 'Lakeside Manufacturing Group',
    'Northstar Data Solutions', 'Riverside Digital Agency',
]

INDUSTRIES = [
    'Technology', 'Finance', 'Healthcare', 'E-commerce', 'Manufacturing', 'Consulting',
    'Education', 'Telecommunications', 'Media & Entertainment', 'Automotive', 'Real Estate',
    'Energy', 'Logistics & Supply Chain', 'Retail', 'Insurance', 'Aerospace', 'Hospitality',
    'Construction', 'Agriculture', 'Cybersecurity',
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
    "Diploma in Computer Engineering", "B.E. in Computer Engineering",
    "M.Tech in Data Science",
]

JOB_TITLES = [
    'Backend Developer', 'Frontend Developer', 'Full Stack Developer', 'Senior Software Engineer',
    'DevOps Engineer', 'Site Reliability Engineer', 'Data Scientist', 'Machine Learning Engineer',
    'Data Engineer', 'QA Engineer', 'Automation Test Engineer', 'Android Developer', 'iOS Developer',
    'Cloud Architect', 'Security Engineer', 'Product Manager', 'UX/UI Designer', 'Business Analyst',
    'Technical Project Manager', 'Engineering Manager', 'Database Administrator', 'Systems Administrator',
    'Network Engineer', 'Solutions Architect', 'Scrum Master', 'Technical Writer', 'Sales Engineer',
    'Customer Support Engineer', 'Blockchain Developer', 'Game Developer', 'Embedded Systems Engineer',
    'AI Research Scientist', 'NLP Engineer', 'Computer Vision Engineer', 'Platform Engineer',
    'Infrastructure Engineer', 'Release Engineer', 'Performance Engineer',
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

CONTACT_FIRST_NAMES = [
    'Priya', 'Arjun', 'Neha', 'Rohan', 'Ananya', 'Vikram', 'Kavita', 'Suresh', 'Meena', 'Rajesh',
    'Sarah', 'Michael', 'Jennifer', 'David', 'Laura', 'James', 'Emily', 'Daniel', 'Rachel', 'Kevin',
]

CONTACT_LAST_NAMES = [
    'Sharma', 'Iyer', 'Gupta', 'Nair', 'Reddy', 'Mehta', 'Kapoor', 'Rao', 'Singh', 'Verma',
    'Johnson', 'Williams', 'Brown', 'Davis', 'Miller', 'Wilson', 'Taylor', 'Anderson', 'Thomas', 'Moore',
]


def _ctc_for(location):
    if 'India' in location or (location == 'Remote' and random.random() < 0.5):
        low = random.choice([4, 6, 8, 10, 12, 15, 18, 22, 25, 30])
        high = low + random.choice([3, 5, 8, 10, 12])
        return f'{low}-{high} LPA'
    low = random.choice([60, 70, 80, 90, 100, 120, 140, 160])
    high = low + random.choice([20, 30, 40, 50])
    return f'${low}k-${high}k'


def _wfh_text(work_from_home):
    return {
        'yes': 'fully remote work flexibility',
        'no': 'an on-site work environment',
        'hybrid': 'a hybrid work-from-home policy',
    }[work_from_home]


def _build_job_description(*, company_name, role, num_positions, location, qualification, ctc, work_from_home, skill_names):
    return f"""{company_name} is hiring {num_positions} {role}(s) to join our growing team in {location}.

Responsibilities:
- Design, develop, and maintain scalable software solutions
- Collaborate with cross-functional teams including product, design, and QA
- Participate in code reviews and mentor junior team members
- Troubleshoot and resolve production issues in a timely manner
- Contribute to architectural decisions and technical roadmap planning

Requirements:
- {qualification} or equivalent practical experience
- Strong hands-on experience with {', '.join(skill_names)}
- Excellent communication and problem-solving skills
- Ability to work in a fast-paced, collaborative environment

We offer a competitive CTC of {ctc} and {_wfh_text(work_from_home)}. This is a great opportunity to make an impact at {company_name}."""


class Command(BaseCommand):
    help = 'Seed synthetic employer accounts with company profiles and job postings (no OpenAI calls).'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=45, help='Number of employer accounts to create.')
        parser.add_argument('--min-postings', type=int, default=15, help='Minimum job postings per employer.')
        parser.add_argument('--max-postings', type=int, default=32, help='Maximum job postings per employer.')
        parser.add_argument('--password', type=str, default=DEFAULT_PASSWORD, help='Password to set on all seeded accounts.')

    def handle(self, *args, **options):
        count = options['count']
        min_postings = options['min_postings']
        max_postings = options['max_postings']
        password = options['password']

        # Pre-create every pool skill once, up front (shared with job_seekers_skill so future matching has real overlap).
        skill_objects = {}
        for name in SKILL_POOL:
            skill, _ = Skill.objects.get_or_create(name__iexact=name, defaults={'name': name})
            skill_objects[name] = skill

        if count <= len(COMPANY_NAMES):
            company_names = random.sample(COMPANY_NAMES, k=count)
        else:
            company_names = [random.choice(COMPANY_NAMES) for _ in range(count)]

        employers_created = 0
        postings_created = 0
        skipped = 0

        for i, company_name in enumerate(company_names, start=1):
            contact_first = random.choice(CONTACT_FIRST_NAMES)
            contact_last = random.choice(CONTACT_LAST_NAMES)
            username = f'hr.{slugify(company_name)}{i:03d}'
            email = f'{username}@example.com'

            if User.objects.filter(username=username).exists():
                skipped += 1
                continue

            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=contact_first,
                    last_name=contact_last,
                    role=User.Role.EMPLOYER,
                    phone=f'+91-{random.randint(7000000000, 9999999999)}',
                )

                employer_profile = EmployerProfile.objects.create(
                    user=user,
                    company_name=company_name,
                    company_size=random.choice(EmployerProfile.CompanySize.values),
                    industry=random.choice(INDUSTRIES),
                    headquarters_location=random.choice(LOCATIONS),
                    is_verified=random.random() < 0.7,
                )

                num_postings = random.randint(min_postings, max_postings)
                for _ in range(num_postings):
                    role = random.choice(JOB_TITLES)
                    location = random.choice(LOCATIONS)
                    num_positions = random.randint(1, 10)
                    qualification = random.choice(QUALIFICATIONS)
                    ctc = _ctc_for(location)
                    work_from_home = random.choices(['yes', 'no', 'hybrid'], weights=[0.25, 0.35, 0.4])[0]
                    posting_status = random.choices(
                        [JobPosting.PostingStatus.OPEN, JobPosting.PostingStatus.CLOSED, JobPosting.PostingStatus.FILLED],
                        weights=[0.8, 0.1, 0.1],
                    )[0]
                    skill_names = random.sample(SKILL_POOL, k=random.randint(4, 10))

                    job_description = _build_job_description(
                        company_name=company_name,
                        role=role,
                        num_positions=num_positions,
                        location=location,
                        qualification=qualification,
                        ctc=ctc,
                        work_from_home=work_from_home,
                        skill_names=skill_names,
                    )

                    raw_extracted_data = {
                        'job_role': role,
                        'job_location': location,
                        'num_positions': num_positions,
                        'required_qualification': qualification,
                        'required_skills': skill_names,
                        'offered_ctc': ctc,
                        'work_from_home': work_from_home,
                    }

                    posting = JobPosting.objects.create(
                        employer=employer_profile,
                        job_title=role,
                        job_description=job_description,
                        job_role=role,
                        job_location=location,
                        num_positions=num_positions,
                        required_qualification=qualification,
                        offered_ctc=ctc,
                        work_from_home=work_from_home,
                        posting_status=posting_status,
                        extraction_status=JobPosting.ExtractionStatus.SUCCESS,
                        raw_extracted_data=raw_extracted_data,
                        manual_review_required=False,
                    )
                    posting.required_skills.set([skill_objects[name] for name in skill_names])
                    postings_created += 1

            employers_created += 1
            if employers_created % 10 == 0:
                self.stdout.write(f'Created {employers_created}/{count} employers, {postings_created} postings so far...')

        self.stdout.write(self.style.SUCCESS(
            f'Done. Created {employers_created} employers (skipped {skipped} username collisions) '
            f'and {postings_created} job postings. Password for all seeded accounts: {password}'
        ))
