"""Create the MediStory demo data (ported from database/medistory.sql).

    python manage.py seed_demo            # add demo data (skips if already seeded)
    python manage.py seed_demo --reset    # wipe demo content first
"""
import shutil
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import Bookmark, Disease, DiseaseRequest, DoctorPoint, Feedback, Like, Question, Scene, Story
from core.services import (
    POINTS_DISEASE, POINTS_FIVE_STAR, POINTS_LIKE, POINTS_SCENE, POINTS_STORY, record_points,
)

User = get_user_model()
PASSWORD = "password123"
STATIC_IMAGES = Path(settings.BASE_DIR) / "static" / "images"

DOCTORS = [
    ("Dr. Rahman Khan", "dr.rahman@medistory.org", "Cardiovascular Health", "MBBS, MD (Cardiology)",
     "Dedicated to bringing complex cardiac concepts down to earth using vivid everyday analogies and patient-first visual narratives.",
     "doctor_magical_storybook.png"),
    ("Dr. Sarah Ahmed", "dr.sarah@medistory.org", "Neurology & Pulmonology", "MBBS, FCPS (Neurology)",
     "Passionate clinical educator making brain physiology and respiratory systems accessible for everyone.",
     "doctor_explaining_family.png"),
]
PATIENTS = [("Alex Morgan", "alex.patient@medistory.org"), ("Maria Garcia", "maria.user@medistory.org")]

# (doctor index, name, category, description, symptoms, causes, risk_factors, prevention, treatment, image)
DISEASES = [
    (0, "Hypertension", "Cardiovascular",
     "Hypertension (High Blood Pressure) is a chronic condition in which the force of blood pushing against the walls of the arteries remains consistently higher than normal, gradually damaging blood vessels.",
     "Headaches, shortness of breath, nosebleeds, dizziness, chest tightness, vision changes.",
     "Excess sodium intake, physical inactivity, chronic stress, smoking, heavy alcohol consumption, kidney disease.",
     "Age over 45, family history, obesity, sedentary lifestyle, high salt diet.",
     "Follow a low-sodium DASH diet, exercise 150 mins weekly, maintain healthy weight, avoid smoking.",
     "Antihypertensive medications (ACE inhibitors, Beta-blockers, Diuretics), routine BP monitoring.",
     "hypertension_story.png"),
    (0, "Diabetes Mellitus", "Endocrine",
     "Diabetes Mellitus is a chronic metabolic disorder characterized by high blood glucose levels resulting from defects in insulin production, insulin action, or both.",
     "Excessive thirst, frequent urination, extreme fatigue, unexplained weight loss, blurred vision, slow healing cuts.",
     "Autoimmune destruction of pancreatic beta cells (Type 1); Insulin resistance paired with pancreatic dysfunction (Type 2).",
     "Obesity, high-processed sugar diet, lack of exercise, genetics, age over 45.",
     "Maintain balanced blood sugar with fiber-rich diet, regular physical exercise, weight management.",
     "Insulin therapy, Metformin, blood glucose testing, dietary modifications.",
     "diabetes_story.png"),
    (1, "Asthma", "Respiratory",
     "Asthma is a chronic inflammatory disorder of the airways characterized by hyper-responsiveness, bronchospasm, and reversible airflow obstruction.",
     "Wheezing, shortness of breath, coughing fits (especially at night or early morning), chest tightness.",
     "Airway inflammation triggered by airborne allergens, cold air, smoke, respiratory infections, exercise.",
     "Allergies, eczema, air pollution exposure, smoking history, family history of asthma.",
     "Avoid allergen triggers, practice pursed-lip breathing, maintain clean air indoor environment.",
     "Inhaled corticosteroids (controllers), short-acting beta-agonists (rescue inhalers).",
     "asthma_story.png"),
    (0, "Anemia", "Infectious",
     "Anemia is a medical condition marked by a deficiency of red blood cells or hemoglobin in the blood, impairing oxygen delivery throughout body organs.",
     "Constant fatigue, pale skin, cold hands and feet, shortness of breath, dizziness, brittle nails.",
     "Iron deficiency, Vitamin B12/folate deficiency, chronic blood loss, bone marrow conditions.",
     "Heavy menstrual periods, poor dietary iron intake, pregnancy, gastrointestinal disorders.",
     "Eat iron-rich foods (spinach, lentils, lean meats) combined with Vitamin C for optimal absorption.",
     "Iron supplements, Vitamin B12 injections, dietary alterations, underlying cause management.",
     "anemia_story.png"),
    (1, "Migraine", "Neurological",
     "Migraine is a complex neurological condition characterized by recurrent, severe throbbing headaches often affecting one side of the head.",
     "Severe throbbing pain, sensitivity to light and sound, visual aura, nausea, vomiting.",
     "Abnormal brain electrical activity triggering pain pathways and temporary blood vessel dilation.",
     "Stress, sleep disruption, hormonal fluctuations, skipped meals, bright fluorescent lights.",
     "Keep a migraine diary, maintain regular sleep schedules, avoid known dietary triggers.",
     "Triptans, pain relievers, preventive beta-blockers, rest in a dark quiet room.",
     "doctor_magical_storybook.png"),
]

# (doctor index, disease index, title, description)
STORIES = [
    (0, 0, "Understanding High Blood Pressure: The Garden Hose Analogy",
     "A simple visual narrative explaining how excessive pressure damages arterial walls behind the scenes over time."),
    (0, 1, "Insulin Delivery Drivers: The Sugar Fuel Crisis",
     "How insulin acts like key-bearing delivery drivers unlocking cellular energy doors throughout your body."),
    (1, 2, "Breathing Through a Pinched Straw: The Asthma Battle",
     "An engaging journey into why lung airways squeeze tight and how inhalers reopen the air passages."),
    (0, 3, "The Low Oxygen Delivery Fleet: Anemia Story",
     "Understanding what happens when half of your blood oxygen trucks are taken out of service."),
]

# Scenes for story 1: (title, narration, medical explanation, image)
SCENES = [
    ("Normal Water Pressure",
     "Imagine a newly built apartment building where every tap flows with a steady, gentle stream of fresh water.",
     "In healthy blood circulation, blood flows smoothly through flexible artery walls at standard pressures (around 120/80 mmHg).",
     "hypertension_story.png"),
    ("Cranking Up the Pressure Knob",
     "To make water flow faster, the building manager cranks the main valve up to maximum speed. Everything seems fine on the surface!",
     "When high sodium, stress, or narrowed vessels occur, the heart pump works harder, raising systemic blood pressure consistently above normal ranges.",
     "hypertension_city_pipes.jpg"),
    ("Micro Cracks in the Plumbing",
     "Behind the apartment walls, high water pressure causes tiny cracks and micro-fissures to appear inside the copper pipes.",
     "Persistent high arterial pressure creates micro-tears in the delicate inner endothelial lining of blood vessel walls.",
     "hypertension_pipe_damage.jpg"),
    ("Repair Crew Plaque Build-up",
     "Maintenance tries patching the cracks with thick sealant, making the inside of the pipes narrower and rougher.",
     "Cholesterol and cellular debris lodge in the damaged artery lining, forming hard plaques that narrow arteries further (Atherosclerosis).",
     "hypertension_stage_diagram.jpg"),
    ("Protecting the Pipe Network",
     "By turning down the main valve and repairing the pipes, normal water flow is restored safely before a pipe bursts.",
     "Lifestyle changes (low salt, exercise) and prescribed blood pressure medications reduce arterial strain and protect heart, brain, and kidney health.",
     "hypertension_detail.jpg"),
]


def copy_media(filename, folder):
    """Copy a bundled static image into MEDIA_ROOT/<folder>/ and return its relative name."""
    source = STATIC_IMAGES / filename
    if not source.exists():
        return ""
    target_dir = Path(settings.MEDIA_ROOT) / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target_dir / filename)
    return f"{folder}/{filename}"


class Command(BaseCommand):
    help = "Load the MediStory demo accounts and content."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing diseases, stories and demo accounts first.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            Disease.objects.all().delete()
            DiseaseRequest.objects.all().delete()
            Question.objects.all().delete()
            DoctorPoint.objects.all().delete()
            User.objects.filter(email__in=[d[1] for d in DOCTORS] + [p[1] for p in PATIENTS]).delete()

        if User.objects.filter(email=DOCTORS[0][1]).exists():
            self.stdout.write(self.style.WARNING("Demo data already present. Use --reset to rebuild it."))
            return

        doctors = []
        for name, email, spec, qual, bio, image in DOCTORS:
            doctors.append(User.objects.create_user(
                email=email, password=PASSWORD, name=name, role=User.Role.DOCTOR,
                specialization=spec, qualification=qual, bio=bio,
                profile_image=copy_media(image, "profiles"),
            ))
        for doctor in doctors:
            doctor.approve("Demo account.")
        admin_email = "admin@medistory.org"
        if not User.objects.filter(email=admin_email).exists():
            User.objects.create_superuser(email=admin_email, password=PASSWORD, name="MediStory Admin")
        patients = [User.objects.create_user(email=e, password=PASSWORD, name=n, role=User.Role.USER) for n, e in PATIENTS]

        diseases = []
        for di, name, cat, desc, sym, cau, risk, prev, treat, image in DISEASES:
            d = Disease.objects.create(
                doctor=doctors[di], name=name, category=cat, description=desc, symptoms=sym, causes=cau,
                risk_factors=risk, prevention=prev, treatment=treat, image=copy_media(image, "diseases"),
            )
            record_points(doctors[di], d.pk, "disease_created", POINTS_DISEASE)
            diseases.append(d)

        stories = []
        for di, dis, title, desc in STORIES:
            s = Story.objects.create(doctor=doctors[di], disease=diseases[dis], title=title, description=desc)
            record_points(doctors[di], s.pk, "story_created", POINTS_STORY)
            stories.append(s)

        for order, (title, narration, explanation, image) in enumerate(SCENES, start=1):
            sc = Scene.objects.create(
                story=stories[0], scene_number=order, scene_order=order, title=title,
                narration=narration, medical_explanation=explanation, image=copy_media(image, "scenes"),
            )
            record_points(doctors[0], sc.pk, "scene_created", POINTS_SCENE)

        alex, maria = patients
        for user, disease, story in [(alex, diseases[0], None), (alex, None, stories[0]),
                                     (maria, diseases[0], None), (maria, None, stories[1])]:
            Like.objects.create(user=user, disease=disease, story=story)
            obj, kind = (disease, "disease") if disease else (story, "story")
            record_points(obj.doctor, obj.pk, f"{kind}_like", POINTS_LIKE)

        Feedback.objects.create(user=alex, story=stories[0], rating=5,
                                comment="The garden hose analogy made hypertension very easy to understand! Fantastic explanation.")
        Feedback.objects.create(user=maria, disease=diseases[0], rating=5,
                                comment="Great medical breakdown of hypertension symptoms and prevention tips.")
        record_points(doctors[0], stories[0].pk, "five_star_feedback", POINTS_FIVE_STAR)
        record_points(doctors[0], diseases[0].pk, "five_star_feedback", POINTS_FIVE_STAR)

        Bookmark.objects.create(user=alex, story=stories[0])
        Bookmark.objects.create(user=alex, story=stories[1])

        DiseaseRequest.objects.create(
            user=alex, disease_name="PCOS (Polycystic Ovary Syndrome)",
            reason="I would love an easy visual story explaining hormonal imbalances in PCOS.",
            status=DiseaseRequest.Status.REQUESTED)
        DiseaseRequest.objects.create(
            user=maria, disease_name="Dengue Fever",
            reason="Can you create a story explaining how dengue virus affects blood platelet counts?",
            status=DiseaseRequest.Status.IN_PROGRESS)

        Question.objects.create(
            user=alex, doctor=doctors[0], disease=diseases[0],
            question="Why does high blood pressure cause no obvious symptoms for years?",
            answer="High blood pressure damages blood vessels gradually over time without causing sharp immediate pain, which is why it is called the silent killer. Routine vitals checking is vital.",
            status=Question.Status.ANSWERED, answered_at=timezone.now())
        Question.objects.create(
            user=maria, doctor=doctors[1], disease=diseases[2],
            question="Can exercise trigger an asthma attack, and how can I prevent it?")

        self.stdout.write(self.style.SUCCESS(f"Demo data loaded. Every demo account uses the password '{PASSWORD}'."))
        for _, email, *_rest in DOCTORS:
            self.stdout.write(f"  doctor:  {email}")
        self.stdout.write("  admin:   admin@medistory.org")
        for _, email in PATIENTS:
            self.stdout.write(f"  patient: {email}")
