"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

Here lifetime access is "the full pack": every objection, model answer and voice clip. Pack.has_pack() reads the
purchases; unlike other apps, the pack stays locked while Stripe isn't set up (people can join the waitlist).
The team pack ($299 once, TeamSales.py) opens the same pack for a manager and their reps.
"""
PRICE = 49
APP_NAME = "Sales Objections Trainer: the full pack"
FREE = ["10 objections with model answers and voice clips", "Recording, the pause meter, notes, review boxes and hands-free runs",
        "Chains, warm-ups and the objection of the week", "A team of three: you and two reps", "The research playbook"]
PAID = ["43 recordings: the course read aloud, 46 minutes",
        "All 1,000 objections for software, SaaS and services deals", "Every model answer with why it works",
        "2,000 voice clips: every buyer line and every answer", "The Québec French library, as it is added to the app",
        "Every future update to the pack"]
CAPS = {}
FREE_CAPS = {}
