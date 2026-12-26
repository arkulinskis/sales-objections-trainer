"""Chain mode: what the buyer says when your answer doesn't end it (written for the ten free objections; public).

CHAINS[oid] = {"second": {move: line}, "third": {"open"|"push": line}, "aim": one tip for the whole chain}
  move  = what you did in your last answer: "ask" (a question), "defend" (explained or defended), "give" (gave
          something away), "step" (offered a next step). You say which one it was; nothing listens to your words.
  third = "open" when the second answer was a question or a next step, "push" when it defended or gave way.
GENERIC does the same for every other objection. LONG and FAST are said when the clock shows a very long or an
instant answer. Clip names: <oid>-<move|open|push>, long, fast (theme/assets/vo/chain/).
"""
MOVES = {"ask": "I asked a question", "defend": "I explained or defended", "give": "I gave something away",
         "step": "I offered a next step"}
CHAINS: dict = {
    "PRC-006": {"second": {
        "ask": "What my team needs is a number I can put in a cell. So what's the number?",
        "defend": "I get that a lot. The next vendor will say the same thing. Is that really the best you can do?",
        "give": "Okay, good. That took ten seconds. So how much more is in there?",
        "step": "I don't have time for another call. Can we settle the rate right now?"},
        "third": {"open": "Fine. If I can get them to sign for nine months, you'd put that lower rate in writing today?",
                  "push": "Then I'll be honest, you're not in my top three on price. Why should I keep you on the list?"},
        "aim": "Keep every price move tied to something you get back: a longer term, a smaller scope, a faster signature."},
    "VAL-001": {"second": {
        "ask": "I don't know that number by heart. Isn't it your job to bring me the math?",
        "defend": "Those are your averages, from your customers. Nobody here has seen a dollar of it yet.",
        "give": "A cheaper price doesn't give me a return. It gives me a smaller loss.",
        "step": "Before I give you another hour, tell me what you'd actually show me."},
        "third": {"open": "All right. If my controller agrees with the churn number, what would you still need from me?",
                  "push": "And if we buy it and churn doesn't move, who explains that to my board? You or me?"},
        "aim": "Stay inside the buyer's own numbers. One number they accept is worth more than five of yours."},
    "TIM-004": {"second": {
        "ask": "What's on fire? Everything. I have two people doing the work of four.",
        "defend": "I believe you. I still don't have one person free to onboard anybody.",
        "give": "It isn't the money. It's that nobody here has an hour to give you.",
        "step": "Two hours next week is two hours I don't have. What would you need from my side?"},
        "third": {"open": "If it's really only read access and one short call, who from your team would do it?",
                  "push": "Look, call me in the spring. I promise I'll pick up."},
        "aim": "Make the first step smaller each time, and say exactly what it costs them in minutes."},
    "AUT-001": {"second": {
        "ask": "Mostly cost, I think. And he hates surprises. I'm honestly not sure what he'd ask.",
        "defend": "Oh, I'm convinced. It's him you'd have to convince, and he isn't on this call.",
        "give": "A discount might help, but he'll still ask me questions I can't answer.",
        "step": "He never joins vendor calls. Could you just send me something I can forward?"},
        "third": {"open": "Okay. If I bring him your page on Thursday, what should I say when he asks why now?",
                  "push": "I don't want to look like I'm pushing a vendor on him. Can we leave it with me?"},
        "aim": "Help the person in front of you look prepared. Never go around them."},
    "NEE-003": {"second": {
        "ask": "Three years from now? The same people who maintain everything else. My team.",
        "defend": "Every vendor tells me maintenance is the hard part. We maintain a claims engine already.",
        "give": "If you can drop the price that fast, that tells me it isn't hard to build.",
        "step": "A week of my lead architect isn't free either. What do I get out of it?"},
        "third": {"open": "And if your cost model says we should build it, you'd really tell me that?",
                  "push": "I'd rather own something average than rent something great. Change my mind."},
        "aim": "Respect the team's skill. Argue about where their time should go, never about whether they could."},
    "CMP-015": {"second": {
        "ask": "Still eighty this year. But unlimited sounds safer to him, you know?",
        "defend": "I like yours better too. But he only reads the bottom line of the quote.",
        "give": "Nice, that helps. But they'll probably drop theirs again tomorrow.",
        "step": "Thursday could work. What do I tell him so he actually shows up?"},
        "third": {"open": "Okay, one page and one number. Which number would you put at the top?",
                  "push": "He just messaged me. He wants to sign with them on Friday. What do I say?"},
        "aim": "Your champion has to win a talk you aren't in. Give them one sentence they can repeat."},
    "RSK-011": {"second": {
        "ask": "What worries them is a client name showing up somewhere it shouldn't. Can that happen?",
        "defend": "That's the policy. I'm asking what stops an engineer of yours from opening a transcript.",
        "give": "A discount doesn't change the risk. Please don't lead with that in front of the partners.",
        "step": "I can set up the call. Which document should they read before it?"},
        "third": {"open": "If a partner asks who can see a recording today, by role, can you list it on one page?",
                  "push": "Our last vendor said the same, and then their supplier had a breach. Why are you different?"},
        "aim": "Answer the exact question first, in one word if you can. Then show where it's written."},
    "PRO-057": {"second": {
        "ask": "The new council date isn't confirmed. It might be five months, it might be seven.",
        "defend": "I understand your costs change. Our rules still ask for the full six months.",
        "give": "Thank you. Could you also confirm the same team for the full six months?",
        "step": "Three months doesn't cover our calendar. What happens in month four?"},
        "third": {"open": "If the change is capped at three percent, can you put that in the extension letter itself?",
                  "push": "Another bidder has already agreed to six months. Will you match that?"},
        "aim": "Give certainty where you can and put a ceiling on the rest. A cap is easier to approve than a maybe."},
    "REN-001": {"second": {
        "ask": "Why are they quiet? Nobody ever showed them. That's sort of your side, isn't it?",
        "defend": "Good for the sixty-four. I'm still paying for fifty-six people who never log in.",
        "give": "So you could have charged me less this whole time?",
        "step": "I've heard about an onboarding plan before. What's different this time?"},
        "third": {"open": "If we go to ninety now, can I add seats back at the same price later?",
                  "push": "My finance team already told me to cut this in half. What do I tell them?"},
        "aim": "Say the weak number before they do. Then offer two honest ways forward, one of them smaller."},
    "SVC-009": {"second": {
        "ask": "My cash planning isn't the issue. Paying for something I haven't seen is the issue.",
        "defend": "Every supplier has costs before delivery. My other suppliers carry them.",
        "give": "Ten percent is still a payment for nothing delivered.",
        "step": "Send the new schedule. But tell me now, what do I accept in week three?"},
        "third": {"open": "If the week three piece fails acceptance, do I owe you anything?",
                  "push": "Then maybe a bigger firm can carry it. Can you afford this project at all?"},
        "aim": "Trade the timing of the money, never the acceptance criteria. Both sides need those clear."},
}
GENERIC: dict = {"second": {
    "ask": "That's a fair question. I'm not sure I have the answer. Why does it matter?",
    "defend": "I hear you. But that's what everyone says. What makes this different for us?",
    "give": "Okay, that was quick. What else can you do?",
    "step": "Maybe. Before I agree to that, what exactly would happen on that call?"},
    "third": {"open": "Suppose I say yes to that. What do you need from me, and by when?",
              "push": "I'm still not convinced. Honestly, why shouldn't I just wait?"},
    "aim": "Answer the new worry, not the first one again. Then end on one small, clear next step."}
LONG = "Sorry, can I stop you there? What's the short version?"
FAST = "That sounded ready made. Did you hear what I said?"
