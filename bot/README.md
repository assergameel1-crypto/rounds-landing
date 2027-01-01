# Hadi for Rounds customers

Same template as the company Hadi (repo hadi-ameen), with customer-service content. Not connected to
any channel yet.

| Part | File | Change it when |
|---|---|---|
| Layer 1: persona | `PERSONA.md` | his voice should change |
| Layer 2: business | `BUSINESS.md` (+ approved lessons in the data folder) | a fact about Rounds changes |
| Layer 3: logic | `brain.py` | a rule changes: safety, handoff, price, age, links, sign-up |
| Self-review | `REFLECTION.md` | he repeats a mistake |
| Engine | `engine.py` | never for content |
| Memory and learning | `memory.py` | retention or the approval gate changes |
| Evals | `evals/cases.json`, `eval_runner.py` | every real mistake becomes a new case |

Before any change goes live:

    python3 bot/test_brain.py && python3 bot/test_engine.py && python3 bot/test_server.py && python3 bot/test_register.py && python3 bot/test_comments.py && python3 bot/test_followup.py && python3 bot/test_nudge.py && python3 bot/test_understanding.py && python3 bot/test_contact.py && python3 bot/test_alerts.py
    python3 bot/eval_runner.py run --mode rules
    python3 bot/eval_runner.py run --mode model --yes     # on the server, where the key is

Status 2026-12-22: all three pass in rules mode. Model mode has never been run: there is no key outside
the server. Open: who gets the handoff alert and how; conversation retention (30 days is a placeholder,
not a decision); channel adapters.

## Public comments (2026-12-23)

`POST /hadi/comment` with `{"channel": "fb" | "ig", "sender": "<contact id>", "text": "<the comment>"}` returns what to do with
one public comment: `reply` ("1"/"0") with `text`, `like` ("1"/"0"), and `dm` ("1"/"0") with `dm_text` when the person should also
get a private message. Hadi reads the comment himself (same persona and facts): a real question gets a short public answer, a kind
word or a contest guess gets a like, a complaint gets nothing in public and a line in `handoffs.jsonl`, a plain insult is hidden
and written there with its comment id (blocking and deleting are done by hand: Meta does not tell us the author). Every decision is
appended to `comments.jsonl` in the data folder (the comment and the action, no name and no id) for the QA review.

Handover rule of 2026-12-23 (owner): Hadi answers everything himself. He hands over, and is then quiet, only when the person asks
for someone more than once, or things escalate (danger, a complaint). A question with no approved answer gets an honest answer
and is logged in `misses.jsonl`; the chat goes on. The daily review shows the owner the open ones (`python3 bot/memory.py misses`).

Style rule of 2026-12-23 (owner): Hadi never says back what the person just said and does not recap the trip. The model is told so
in `PERSONA.md` and the prompt, and `brain.trim_echo` removes an echo that still slips through.

The messaging provider can post only one fixed public reply under every comment, so the public side runs from
`comments_poller.py` (container `rounds-landing-hadi-comments`): it reads new comments from Meta every two minutes and
posts Hadi's decision. It is off until `hadi.env` sets `HADI_COMMENTS_MODE` (`dry` decides and logs only, `live` posts)
and a Page access token with `pages_read_engagement`, `pages_read_user_content` and `pages_manage_engagement` is saved
in `ai-data/meta_page.token` on the server. Nothing written before its first start is answered. Not yet run against Meta.

## The link always comes with the other way (2026-12-24)

The ad button's ready-made message used to get the link alone. Owner: "why doesn't he offer to sign them up himself?"
Now the first link in a chat ends with «أو أسجّلك أنا هنا في المحادثة، نبدأ؟». A clear yes starts the sign-up here, asks
only for what is missing, and drops the ten-minute reminder. «تمام» can also mean "I will use the link", so Claude reads it.
The link goes alone when they asked for the link itself, and the offer is made once per chat.

## Only what is missing is asked (2026-12-24)

A woman named Rehab was asked «ذكر ولا أنثى؟» twice by a Hadi already using the feminine with her, and would then have been asked
for the number she was writing from. Owner: "we don't want stupidity". Now, once the name is typed:

- A clear first name answers the gender question. The two name lists in `brain.py` are checked against the registrations (first
  names and counts only); names both men and women carry (نور، رضا...) are left out and still asked, and so is a name that
  disagrees with how the person speaks.
- On WhatsApp the number they write from is used. Hidden numbers, Facebook and Instagram are still asked.
- The last step says what was filled in («هسجّلك «أنثى» برقم الواتساب ده. لو حاجة غلط اكتبلي الصح.») above the unchanged consent
  wording. «لا، ذكر», another number, or «رقم تاني» puts it right there. The name and the number are never written in that line,
  because Hadi's lines are kept in the chat history.
- Someone who said there are no fixed times («مفيش مواعيد منتظمة») is not asked «وبترجع الساعة كام؟» after signing up.

## A first message that arrives with no text (2026-12-24)

A customer wrote from an ad and Manychat got the event without her words, so Hadi stayed silent. Now, on WhatsApp only and only
in a chat where nothing was ever said, the server waits 6 seconds for the real text (Manychat gives up at 10), then sends
`engine.LOST_HELLO` (the owner's words) once. A registered number gets «تسجيلك وصل» instead. An event with no text in a running
chat is still our own message and stays silent. If the team writes first to someone new, WhatsApp refuses a free message to a
person who has not written, so the hello does not reach them.

30 Dec 2026: that dropped hello used up the only one, so when the person's own first message also arrived empty Hadi said nothing. Now a
hello that came after a message we wrote down (`/leads/hadi/sent`) may be said once more (`engine.hello_to_ours`), and never a third time.

After a restart, a long text repeated by a message we sent from the app is recognised from the saved chat (no double answer).

## The reminder after the form link (2026-12-23)

Owner: when someone says they will register themselves and gets the link, look ten minutes later; if they did not register,
say so once and offer to finish in the chat. How it works:

1. Every form link Hadi sends carries that chat's own code: `?src=hadi_wa_<8 characters>` (shown as `hadi_wa` on the team page).
2. `/reply` returns `"followup": "1"` while a link is out and nothing says how it ended. The provider then waits ten minutes and
   posts `{"channel", "sender", "lead": {"phone", "wa"}}` to `/followup`, which returns `send` ("1"/"0") and `text`.
3. `/followup` asks the database one yes/no question (`api.is_registered`: this chat's code, or on WhatsApp its own number).
   Without the WhatsApp number (`lead.wa`) we do not know, so nothing is sent.
   Registered, still writing, said "later", handed to the team, asked us to stop, already reminded, or could not check: nothing is sent.
4. A yes to the reminder starts the registration in the chat; the trip is asked first if it is not known yet.

## Claude reads first (2026-12-23, evening)

Owner: "Claude understands me in a chat, so why does Hadi not?" The cause was ours, in two places. A layer of keyword rules
answered many messages before Claude saw them («انا اورليدي سجلت علي اللينك» got the link again because of the word «اللينك»), and
Claude was never told whether the person is registered. Now:

1. Every message starts with a look at the registrations (`api.is_registered`: this chat's code, or its own number), until the
   answer is yes. The result is in Claude's context as «مسجّل عندنا»: yes, no, or unknown. A registered person is never asked about
   the trip and never sent the link.
2. When Claude is available he decides what the message means and what happens next, through `step` in `hadi_reply` (`talk`,
   `just_reply`, `send_link`, `register_here`, `not_now`) and `says_registered`. The code only carries it out.
3. Still fixed, before Claude: danger, opt-out, under 18, a second request for a person, one plain price / launch / insurance / company
   question, the strict registration answers, and consent, which is only ever the person's own clear «موافق».
4. The older keyword answers remain as the fallback when Claude is down or a chat is over its daily limit.

Result on the real model (Claude Opus 5.6, 23 Dec): 69/71, then 71/72 after the two fixes; the one left was a correct reply
(«تسجيلك واصل عندنا») the check did not know, so the word was added to it. The live bot's look-up of a real registration is checked at deploy.

## A reply on several lines (2026-12-24)

Someone answered the campaign message with the two times on two lines and heard nothing. Manychat puts the customer's words into
the request body itself; with plain quotes around the variable, a line break or a quote made the body invalid, so Manychat refused to
send it («Invalid payload json» in its Logs, 12 times since 22 Dec) and our server never saw it. Fixed in the WhatsApp Default Reply
automation: `text` and `name` are now set to «Encode to JSON» with no quotes around them:

    {"channel":"wa","sender":"{{user_id}}","text":<Last Text Input, encoded>,"lead":{"phone":"{{phone}}","wa":"{{wa_id}}"},"name":<First Name, encoded>}

Any new automation that calls `/hadi/reply` must do the same. The fix was first made on WhatsApp only, and on 24 Dec 18:28 an Instagram
customer writing on two lines was lost the same way: Instagram and Facebook (the reply and the 10-minute follow-up of each) were fixed that evening. On our side: a line break that is not encoded and an empty (null)
text are accepted, a second or corrected time from a campaign person is saved in `campaign.jsonl` as well, and Claude is told that
we wrote to this person first and what we asked.

## People whose number is hidden (2026-12-24)

With WhatsApp usernames a person can write to us without showing a number. Manychat then opens a new contact for them, even when we
had just written to their number, so Hadi treated a registered man (one of the first 100) as someone new. Now, on WhatsApp only:

- A first message that is just the trip times (an answer to our message) gets one question: which number did you register with?
  The number is looked up, the times are saved in `campaign.jsonl` with their code, and they get the normal campaign answer.
- Any mobile number written in the chat is looked up in the registrations (three per chat at most). It is not saved with the chat.
- Claude is told that the number is hidden, so he asks for it once instead of walking them through sign-up.

## Times reach the registration (24 Dec 2026)

Until 24 Dec a person's answer to «بتخرج وبترجع الساعة كام؟» was kept in `campaign.jsonl` only, «to be applied by hand», so the
registrations page showed them without a time. Now `times.py` runs inside the Hadi container: every new line is read by Claude into two
clock times (HH:MM) and saved through `api.set_trip_times`, a database function that changes the two times and the words, nothing else.
- A line is ticked off in `campaign_applied.txt` only after the database accepted it; anything that failed is tried again every five minutes.
- A part the person did not mention keeps its old value. A range takes its first time; their words are shown under the times on the page.
- By hand: `docker exec rounds-landing-hadi python /bot/times.py --list` (codes and times only).
- In-chat registration asks for both times in one question, keeps the words, and asks once for the way back after saving if it is missing.
- The website form asks once for missing times; pressing «سجّلني» again sends without them.

## From the website to WhatsApp (24 Dec 2026)

Two steps on the website send people here, because about 80 people a day registered and none of them was pointed to the chat:
- After «سجّلني» the success screen has «كمّل على الواتساب». Its ready message carries the registration code («كود التسجيل: ……»).
  `engine.py` looks the code up through `api.lead_trip`, treats the person as registered (also when WhatsApp hides the number), and asks
  only for the times that are missing. The answer goes the usual way: `campaign.jsonl`, then `times.py`.
- Closing the form without registering shows one offer to sign up on WhatsApp. The next close closes.
- The code is also part of the person's invite link, so Hadi never reads the trip back to whoever sends it.
- Counted in Meta as `WhatsAppAfterSignup` and `WhatsAppInsteadOfForm`; in Hadi's events as `site_signup`.

## No ready-made replies (owner, 2026-12-24)

Owner: Hadi has information, goals and rules, but he is a language model and can answer anyone about anything, with guard rails. So:
- Claude reads and writes the answer to every message, the one short question («بكام؟») included. The approved lines are his source only.
- The rails: `guard()` (forbidden words, any currency, promises, names, links other than ours, phones) and `topic_guard()` (no number after a
  price question, no date after a launch question, no word on cover or who pays after an insurance question). A refused reply is written again once with the reason; a busy Claude is asked again at once.
- Fixed text is left only for: danger (122), opt-out, under 18, a handover, the sign-up steps and the consent, the ad button's link, and Claude being down.
- Facts he lacked are added to `BUSINESS.md`, never as a reply to copy. Added: rounds are recurring, any days of the week; one-off trips are not in
  the first version (BUS-038 / PRD-025).
- No question is glued to the end of his answers: he is told what is still missing and asks for it when it fits.
- Public comments (owner, 24 Dec 19:37: «وقفها طبعا»): the two Manychat automations that sent everyone the same private message after a keyword
  comment («Facebook comments - Hadi», «Auto-DM links from comments») are STOPPED, not deleted. Hadi's public answer is the only one, and he
  invites the person to write to the Page; `comment_guard()` refuses a promise that we will write to them. A refused answer is written again once.
- The ten-minute reminder is his too: he reads the chat and either writes one line of his own or stays quiet when the person closed it. The choice
  buttons (معايا عربية / بدور على مشوار / عندي سؤال) go once per chat with the first answer; they no longer depend on the greeting's exact words.

## Someone who answered is not asked again (25 Dec 2026)

A customer gave her two times in words («... الي ربع ...»), was asked for them again, gave them again, quoted her own message with
«اهوه», and got the same sentence a third time. Claude had understood; our code threw his answer away. `brain.py` accepted a time of
at most 25 letters and dropped anything longer without a trace, and at the `register_here` step it then sent its own fixed question
in place of Claude's reply. Now:

- Claude returns the times twice: the person's words (`time`) and what he understood (`depart`, `back`, HH:MM). The code checks the
  clock format, and accepts a clock time only when the person did write an hour in this chat. Long answers are shortened, never
  dropped (places too). Both clock times are saved with an in-chat registration.
- One question never goes out twice in a row in the same words, whoever wrote it. Claude is told and looks again (`BLOCKED["repeat"]`);
  if he still hears nothing, an hour they wrote is kept in their own words for `times.py`, or the question is put differently
  (`brain.AGAIN`). The sign-up steps (name, birth date...) still come back after a question of theirs, on purpose.
- Only the missing time is asked for: `ASK_BACK` or the new `ASK_OUT`.
- **Quoted replies do not reach us.** WhatsApp gives the provider only the id of the quoted message, and Manychat has no field for it:
  its system fields hold «Last Text Input» and nothing about a reply (checked 25 Dec: help.manychat.com/en/articles/17741980-system-fields).
  So `/reply` sees «اهوه» alone. Claude is told that, and looks for the answer in the person's earlier messages; if nothing there fits,
  he says the quoted message is not visible to him and asks for that one thing.
- Tests: `test_understanding.py`, and eval cases `times_*`, `points_*`, `only_one_time_said`. An eval case can now start inside a chat
  (`seed`), and every chat of more than one turn is checked for a question asked twice in a row.

## The choices come with the first answer (25 Dec 2026)

Someone pressed the ad's button, got the link and «أو أسجّلك أنا هنا، نبدأ؟» with no buttons, wrote where they work, and only then was asked
«معاك عربية ولا بتدوّر على مشوار؟» with the buttons. `engine.show_buttons()` refused the buttons in any message that carried the form link. Now:

- The offer ends with its first question (`brain.offer_here()`: the next thing we do not know), and `"menu": "1"` goes out with that same message.
  Role already known: no buttons, the next missing thing is asked. The buttons still go once per chat, and the question alone works without them.
- A tap on «معايا عربية» or «بدوّر على مشوار» after the offer starts the sign-up at once, with no model call. Any other trip answer after the offer starts it too.
- What was said in any earlier message is not asked for: `brain.recall()` reads the kept chat again for the role and the route, Claude is told to look
  back before he asks, and what he heard counts even when the wording of his reply was refused (`hear_trip()` runs before the guard).
- **Manychat**: `menu` and `followup` can now both be "1" in one answer. The branch that sends the text with buttons must go on to the same
  10-minute follow-up step as the branch without buttons.
- Eval cases: `ad_choices_come_first`, `ad_tap_starts_signup`, `role_said_before_signup`, `role_in_odd_words_long_before`, `workplace_after_offer_fb`,
  and the check types `menu` and `first_reply`.

## One message to people who wrote and did not finish (25 Dec 2026)

Automatic: after every WhatsApp message the provider waits twelve hours (going on only between 9:00 and 22:30, so at most 22.5 hours)
and posts `{"round": "nudge", "channel", "sender", "lead"}` to `/followup`. Hadi reads the chat and writes one message, or leaves the
person alone. Nothing goes out when they wrote again since (the later wait decides), registered, asked for a person or for silence,
had one in the last seven days, or more than 23.5 hours passed since their last message (the free window).

The texts are written ahead: a background pass every ten minutes (`nudge.forever`) prepares them from ten hours after the last
message, because the provider asks for everyone who waited overnight at once, at 9:00. `/hadi/followup` has its own request limit in
`web/default.conf` for the same reason.

Reviewed round: `nudge.py prepare` writes the texts without sending, `show` prints them for a person to read, `drop --id` takes one
out. The next `/followup` with `"round": "nudge"` for that chat gives out the prepared text.

## Comments under ads (25 Dec 2026)

An ad made from an Instagram post lives on Facebook as a separate post that is on none of the Page's lists, and Hadi's access may not
ask for the list of ads. So every such ad is written in `hadi-data/ad_posts.txt`, one id a line (`#` starts a note): the video id in
the link of «Facebook post with comments» in Ads Manager. No restart is needed. Add the line on the day the ad is launched. Older Page
posts than the newest 15 are looked at every half hour.


## Messages sent from the WhatsApp app (25 Dec 2026)

Past the free 24 hours the owner sends from the WhatsApp app, not from the provider, so Hadi never sees those messages. Each one
is written to `outreach.jsonl` in the data folder (`{"k": SHA-256 of 01xxxxxxxxx, "at": seconds, "text": ...}`) before it is
sent. When that number answers, the text is put in the chat first, so a bare «أه» is read against what we asked.
Tests: `test_outreach.py`. For 90 seconds after
that line their old last word, which the provider sends again because of our message, is not answered. When the number is hidden, write
`"c"` (the name of their chat file, without `.json`) instead of `"k"`.

**A batch (29 Dec 2026).** Before sending, from the registrations page signed in as the team:
`fetch('/leads/hadi/sent', {method: 'POST', headers: {'X-Rounds': '1', 'Content-Type': 'application/json'}, body: JSON.stringify({phones, text})})`
(100 numbers at most). It writes the lines above with `"echo": 1`: for six hours, the first time a person's old last word comes back it
is taken for the echo of our message and not answered, once; anything else they write is answered as usual. Add `"sent": true` for a
batch that has already gone out: Hadi learns what we wrote and waits for no echo.
Someone whose number is hidden (a WhatsApp username) is known by the number they signed up with in the chat; if there is none, the first
repeat of their last word while any batch is out is taken for the echo too (30 Dec 2026).

## A number that is not in the registrations (26 Dec 2026)

Every number in a message is looked up (three per chat at most), then the one the person writes from. If none is there, the chat remembers
it (`not_found`), so the next message does not go back to «unknown», Claude is told to say so and to offer the sign-up here, and
`brain.false_arrival()` refuses any reply that says the registration arrived. Tests: `test_not_found.py`.

## A message with no words: a shared post, a photo, a voice note (26 Dec 2026)

Someone sent us our own reel on Instagram with nothing written and heard nothing. Two causes, two parts:

- **On the server:** a bare link (a file, or a post pasted alone) no longer gets one fixed line. Claude is told what happened
  (`engine.WORDLESS`) and writes the answer, with the usual rails; when he is down, a new person gets the owner's hello. In the middle
  of a sign-up it is never taken for the answer. Stickers and lone emoji stay silent. Once per ten minutes per chat.
- **At the provider:** on Instagram a shared post opens a chat in Manychat («Shared a post with you») but starts no automation, not even the
  Default Reply (checked 26 Dec; Manychat staff say the same). Its «New contact» rule tells us instead, live since 26 Dec as «Hadi - Instagram
  first contact without words»: Smart Delay 1 minute > Instagram messaging window is recent > External Request to `/hadi/reply` with
  `"event": "new_contact"` > send `hadi_reply`. The menu buttons lead to a second External Request without the event. Whoever wrote in that minute was
  answered already, so the server stays silent. Not covered: someone we already know who later shares a post with no words.

Tests: `test_wordless.py`.

## The customer-service numbers (29 Dec 2026)

Owner: everyone who writes is told they can reach us at any time, WhatsApp 01278301122 and calls 01215559235.

- `engine.add_contact()` puts `brain.CONTACT` under Hadi's first answer in every chat, on every channel, and again only in a chat still
  going a week later (`CONTACT_AGAIN`). It waits while someone is in the middle of the sign-up steps, and never goes under an opt-out or the
  emergency number.
- Asked for a number, Hadi writes them himself, and they are not added a second time. `guard()` lets these two through and no other.
- To change a number: `CARE_WA` / `CARE_CALL` in `brain.py`, and the line in `BUSINESS.md`. Tests: `test_contact.py`.

## The team is told on WhatsApp (29 Dec 2026)

Owner: Hadi must tell a technical problem from customer service himself. Technical goes to Essam and Asser, customer service to Younes.

- Claude fills `team` (`tech` / `care` / nothing) and `team_note` in `hadi_reply`. What he answers himself is sent to nobody. A question with no
  approved answer, a complaint and a request for a person are `care`; danger goes to all three.
- `engine.tell_team()` puts one line in `alerts.jsonl`; `alerts.py` sends it, tries again when the provider is down, and removes the number (the name stays) once
  everyone has it. The same matter is not sent twice in six hours. A hidden number that is written later is sent after it.
- The alert carries the matter in one short line and, in quotes, only the message it is about; the one before it comes too when it is a very short one
  (`engine.his_words`). The fixed words around them are in WhatsApp's template: changing those needs a new approval, so they were left.
- Hadi may say the team was told only when it is (`brain.nobody_told`), and never when they will answer.
- **Turn on:** `bash alerts-setup.sh TECH_IDS CARE_IDS FLOW` on the server; it asks for the key.
- **Set up once at the provider:** the three people as WhatsApp contacts; four text fields `alert_kind`, `alert_who`, `alert_issue`, `alert_said`; a
  utility template with those four; an automation that sends it with «Send outside 24-hour window». Then in `hadi.env`:
  `HADI_TEAM_TECH`, `HADI_TEAM_CARE`, `HADI_ALERT_FLOW`, and the API key in `ai-data/manychat.key`. Until all are there nothing is sent.
- Check: `docker exec rounds-landing-hadi python /bot/alerts.py status`, then `... alerts.py test tech` and `... alerts.py test care`.
- **Photos: Hadi reads them** (owner, 29 Dec 2026). `photos.read` opens the link for one answer, only from ManyChat's and Meta's file addresses, and saves
  nothing. Claude sees the photo, answers, and marks `team` as for words: an error screen goes at once to Essam and Asser with the link, a question he
  answered goes to nobody. The chat keeps one line of what was in it (`seen`), without names, numbers or anything from an ID. Photos within 30 seconds of
  each other get one answer, and each is still read and routed.
- **Voice notes, videos, and a photo that did not open** (or Claude is down) go unread as links (`engine.media_in`): to whoever was told about the chat
  already, or to customer service. If the matter turns out to be technical, the links go with that alert too. Five files a day from one chat. Links,
  because a template cannot carry a file that changes and the provider's API does not send audio on WhatsApp
  (manychat.github.io/dynamic_block_docs/channels, read 29 Dec 2026).
- Live since 29 Dec 2026. Tried that day: the test alerts reached all three on WhatsApp within 25 seconds, and one real error screenshot was read and marked
  `tech` in 6.5 seconds (a dry run, nothing sent). Not seen yet: a voice note, and a photo from Instagram or Messenger. Known host:
  `manychatuserdomainold.com`. A file from another address is forwarded unread, with a warning in the alert: add the host to `photos.TRUSTED` if it is
  the provider's. Photos sent by one of the three team members are read but not forwarded.
- **One of the three writes back** (owner, 29 Dec 2026): within two days of an alert, `engine.colleague` gives Claude the alerts that person got and the
  customers' chats, and he answers as a colleague, or not at all when no answer is needed. It is kept apart from the customer chat and tells nobody. If they
  are trying him as a customer, they are treated as one. He cannot write to the customer or close anything, and says so. «تم الاستلام» stays silent.
- Public comments are not part of this. Tests: `test_alerts.py`, eval cases `team_*` (real model only).

## 30 Dec 2026: what is asked beside an answer, and a registration found half way

- A question or a worry beside an answer («تمام خليني معاك بس محتاجة اعرف الأسعار») is answered before the next sign-up step. Claude marks it with `also`;
  a price, safety or launch word the rules know counts too. Before, only a question mark did, and the plural «الأسعار» was not known as a price word.
- Every message is looked up in the registrations. Once one is found (their own number, or one they write), the sign-up in the chat stops at any step.
- «تمام 👌» does not open two messages in a row, and is not put under an answer.
- Tests: `test_also.py`; on the real model `live_also_check.py`.

## 1 Jan 2027: the app is out, so it is not «coming soon»; and the gate is green again

- Someone who only wanted to follow the idea was told «التطبيق نازل قريب جداً». `brain.app_soon()` refuses a reply that says the app is still to come
  and names neither phone, and Claude writes it again with the reason. Not when the person's own message says which phone they have. Chats, messages
  with no words, public comments. Tests: `test_app_out.py`.
- The customer-service line to a woman is «وتقدري تتواصلي معانا» (was «تتواصل»).
- The consent kept with a sign-up in the chat now names the policy of 30 Dec 2026, as the website form does (`POLICY_VERSION`): the privacy page
  changed that day and the terms did not, so the version is the newer of the two dates shown on the pages. `test_register.py` checks exactly that.
- Checks that still expected wording from before 29 and 30 Dec were brought up to date: the name question without a second «تمام 👌»
  (`test_register.py`), and the eval cases `price_never_a_number` and `registered_and_nobody_called` (the iPhone app is out).
