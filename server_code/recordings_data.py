"""The recordings of this course. Written by APP_MAKER/new-dawn/voice_rollout.py: don't edit, run it again.

TRACKS = (id, file on Cloudflare, number of its group, title, language, seconds, 1 = free sample, page of the app it stands on)."""
COURSE = "salesobjections"
GROUPS = [
    "Techniques",
    "Principles",
    "Channels"
]


def also(user):
    """Who may listen besides buyers and admins: their team holds the team pack."""
    from . import Team
    return Team.has_seat(user)


TRACKS = [
    ("tech-laer", "tech-laer-c0229bbf", 0, "Listen, Acknowledge, Explore, Respond", "en", 76, 1, "playbook/laer"),
    ("tech-clarify", "tech-clarify-ee9ccf98", 0, "Clarify before you answer", "en", 60, 0, "playbook/clarify"),
    ("tech-isolate", "tech-isolate-e1e4229f", 0, "Isolate the real objection", "en", 57, 0, "playbook/isolate"),
    ("tech-label", "tech-label-9d1032c0", 0, "Label the emotion (tactical empathy)", "en", 59, 0, "playbook/label"),
    ("tech-mirror", "tech-mirror-b1be552d", 0, "Mirror the last words", "en", 52, 0, "playbook/mirror"),
    ("tech-calibrated", "tech-calibrated-2310a475", 0, "Calibrated how and what questions", "en", 61, 0, "playbook/calibrated"),
    ("tech-accusation_audit", "tech-accusation_audit-b6bf6651", 0, "Accusation audit", "en", 62, 0, "playbook/accusation_audit"),
    ("tech-feel_felt_found", "tech-feel_felt_found-b561bd12", 0, "Feel, felt, found", "en", 68, 0, "playbook/feel_felt_found"),
    ("tech-third_party", "tech-third_party-9a35c26c", 0, "Third-party story", "en", 62, 0, "playbook/third_party"),
    ("tech-reframe", "tech-reframe-9272aefb", 0, "Reframe the frame", "en", 63, 0, "playbook/reframe"),
    ("tech-cost_of_inaction", "tech-cost_of_inaction-5628390f", 0, "Cost of doing nothing", "en", 60, 0, "playbook/cost_of_inaction"),
    ("tech-roi", "tech-roi-d9adab7b", 0, "ROI and payback math", "en", 68, 0, "playbook/roi"),
    ("tech-tco", "tech-tco-8e2a4223", 0, "Total cost of ownership", "en", 69, 0, "playbook/tco"),
    ("tech-gap", "tech-gap-4aa2c226", 0, "Current state versus future state gap", "en", 62, 0, "playbook/gap"),
    ("tech-spin_implication", "tech-spin_implication-78099925", 0, "Implication questions (SPIN)", "en", 62, 0, "playbook/spin_implication"),
    ("tech-challenger_teach", "tech-challenger_teach-47adb1ee", 0, "Teach a commercial insight", "en", 62, 0, "playbook/challenger_teach"),
    ("tech-boomerang", "tech-boomerang-ed555a39", 0, "Boomerang: turn the objection into the reason", "en", 60, 0, "playbook/boomerang"),
    ("tech-give_get", "tech-give_get-023c299b", 0, "Trade, never give: the give-get", "en", 59, 0, "playbook/give_get"),
    ("tech-unbundle", "tech-unbundle-c7cde6cf", 0, "Unbundle or rescope", "en", 63, 0, "playbook/unbundle"),
    ("tech-options", "tech-options-3c132979", 0, "Good, better, best options", "en", 67, 0, "playbook/options"),
    ("tech-anchor", "tech-anchor-cb118cf5", 0, "Anchor on value before price", "en", 63, 0, "playbook/anchor"),
    ("tech-social_proof", "tech-social_proof-0a42069c", 0, "Peer proof and references", "en", 63, 0, "playbook/social_proof"),
    ("tech-risk_reversal", "tech-risk_reversal-d97b7005", 0, "Risk reversal: pilot, phase or exit clause", "en", 65, 0, "playbook/risk_reversal"),
    ("tech-mutual_plan", "tech-mutual_plan-bf8505d0", 0, "Mutual action plan", "en", 66, 0, "playbook/mutual_plan"),
    ("tech-compelling_event", "tech-compelling_event-f37b02f4", 0, "Tie to a compelling event", "en", 62, 0, "playbook/compelling_event"),
    ("tech-champion_enable", "tech-champion_enable-25707d4c", 0, "Arm your champion", "en", 61, 0, "playbook/champion_enable"),
    ("tech-multithread", "tech-multithread-2b9040a1", 0, "Multi-thread to the economic buyer", "en", 63, 0, "playbook/multithread"),
    ("tech-upfront_contract", "tech-upfront_contract-b04a8bae", 0, "Up-front contract", "en", 64, 0, "playbook/upfront_contract"),
    ("tech-negative_reverse", "tech-negative_reverse-8714587f", 0, "Negative reverse and the takeaway", "en", 65, 0, "playbook/negative_reverse"),
    ("tech-trial_close", "tech-trial_close-420a01c7", 0, "Trial close", "en", 53, 0, "playbook/trial_close"),
    ("tech-summary_close", "tech-summary_close-68a3cc96", 0, "Summary close with a next step", "en", 65, 0, "playbook/summary_close"),
    ("tech-defer", "tech-defer-8eca63f4", 0, "Park it with permission", "en", 61, 0, "playbook/defer"),
    ("tech-redline_trade", "tech-redline_trade-7349154d", 0, "Trade term for term on redlines", "en", 69, 0, "playbook/redline_trade"),
    ("tech-precedent", "tech-precedent-5707dae5", 0, "Point to standard terms and precedent", "en", 70, 0, "playbook/precedent"),
    ("tech-usage_proof", "tech-usage_proof-04542ae4", 0, "Usage and adoption evidence", "en", 66, 0, "playbook/usage_proof"),
    ("tech-success_plan", "tech-success_plan-66ea40bb", 0, "Joint success plan", "en", 69, 0, "playbook/success_plan"),
    ("principles", "principles-2b226b5f", 1, "The principles", "en", 148, 0, "playbook"),
    ("medium-phone", "medium-phone-6a8723ab", 2, "Phone call", "en", 58, 0, "playbook"),
    ("medium-video", "medium-video-d60e872e", 2, "Video call", "en", 63, 0, "playbook"),
    ("medium-inperson", "medium-inperson-352b74d7", 2, "In person", "en", 58, 0, "playbook"),
    ("medium-email", "medium-email-4542a845", 2, "Email", "en", 57, 0, "playbook"),
    ("medium-rfp", "medium-rfp-a0463f4e", 2, "RFP, redlines or procurement portal (written)", "en", 64, 0, "playbook"),
    ("medium-chat", "medium-chat-5080ae78", 2, "LinkedIn, Slack or Teams message", "en", 52, 0, "playbook"),
]
