"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

Here lifetime access is "the full pack": every objection, model answer and voice clip. Pack.has_pack() reads the
purchases; unlike other apps, the pack stays locked while Stripe isn't set up (people can join the waitlist).
"""
APP_NAME = "Sales Objections Trainer: the full pack"
FREE = ["10 objections with model answers and voice clips", "Recording, notes, review boxes and hands-free runs",
        "The research playbook"]
PAID = ["All 1,000 objections for software, SaaS and services deals", "Every model answer with why it works",
        "2,000 voice clips: every buyer line and every answer", "Every future update to the pack"]
CAPS = {}
FREE_CAPS = {}
