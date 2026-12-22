# Failure review

Protocol section 11, check 6. Fiction questions only: 14 found by descriptors and not by dense, 20 found by dense and not by descriptors.
"Found" means the source chunk is in the first 10. Up to 20
questions are picked at random with the seed `failures-v1`; when fewer
qualify, all of them are here.

Read each question and write its cause on the empty line under Cause. Then group the
causes and describe the groups, for example "the descriptor named the theme", "the
descriptor made something up", or "a name-heavy question that BM25 wins".

## The groups

Claude (Opus 5.6) suggested a cause for each question, and the author accepted
all 34 on 2026-12-21 (deviation 4 of the protocol). Claude then corrected the
wording of causes 1 and 2 of the second list; their group is the same.

| Side | Group | Questions | Numbers |
|---|---|---|---|
| Found by descriptors | A. The descriptor named the action or event | 8 | 1, 4, 5, 6, 7, 8, 10, 12 |
| Found by descriptors | B. The descriptor named the idea or feeling | 6 | 2, 3, 9, 11, 13, 14 |
| Found by dense | C. The names were lost, in the question's descriptors or in the passage's, and the rest was too general | 13 | 1, 2, 3, 4, 6, 7, 8, 11, 12, 13, 15, 16, 19 |
| Found by dense | D. The passage's 8 descriptors left out the detail | 7 | 5, 9, 10, 14, 17, 18, 20 |

- **Names.** Both prompts tell the model not to use names, so group C follows
  from the design. This review does not show that names would have fixed it.
- **BM25.** It found the source chunk in the first 10 for 12 of the 14
  questions that `descriptors` found and `dense` did not. So `descriptors`
  added little that word search did not already find.
- **Invented descriptors.** No failure here was clearly caused by one. Check 5
  measures that.
- **Limits.** Each question has one main cause, and the choice is a judgement.
  Some could be in two groups. The questions are fiction only.

## Found by descriptors, not by dense (14 questions)

### 1. draft-064 (drafted, interpretive)

**Question:** Why did the mob bring a war engine to use on the prisoners?

**Rank of the source chunk:** bm25 1, dense 23, bm25+dense 2, descriptors 1, dense+descriptors 2, all 1

**Question descriptors:** mob violence against prisoners; use of war engine; siege weapon on captives; collective punishment; extreme force against detainees

**Chunk descriptors:** cave-tigers set loose; tunnel assault casualties; plunder and prisoners taken; mob debate over prisoners' fate; disorderly leaderless mob; stronger men dominate decision; war engine brought up; prisoner placed in catapult

**Source chunk** (c-j-cutcliffe-hyne_the-lost-continent.epub, chunk 122, chapter VII: The Biters of the Walls (Further Account)):

> At the first alarm the great cave-tigers were set loose, and these raged impartially against keeper and foe. Of those that went in through the tunnel, not one in ten returned, and there were few of these but what carried a bloody wound. Some, with the ruling passion still strong in them, bore back plunder; one trailed along with him the head of the captain of the gate; and amongst them they dragged out two of the warders who were wounded, and whom revenge had urged them to take as prisoners.
>
> Over these two last a hubbub now arose, that seemed likely to boil over into blows. Every voice shouted out for them what he thought the most repulsive fate. Some were for burning, some for skinning, some for impaling, some for other things: my flesh crept as I heard their ravenous yells. Those that had been to the trouble of making them captive were still breathless from the fight, and were readily thrust aside; and it seemed to me that the poor wretches would be hustled into death before any definite fate was agreed upon, which all would pass as sufficiently terrific. Never had I seen such a disorderly tumult, never such a leaderless mob. But, as always has happened, and always will, the stronger men by dint of louder voices and more vigorous shoulders got their plans agreed to at last, and the others perforce had to give way.
>
> A band of them set off running, and presently returned at snails’ pace, dragging with them (with many squeals from ungreased wheels) one of those huge war engines with which besiegers are wont to throw great stones and other missiles into the cities they sit down against. They ran it up just beyond bowshot of the walls, and clamped it firmly down with stakes and ropes to the earth. Then setting their lean arms to the windlasses, they drew back the great tree which formed the spring till its tethering place reached the ground, and in the cradle at its head they placed one of the prisoners, bound helplessly, so that he could not throw himself over the side.

**Cause:** A, action named: the descriptor "war engine brought up" names the event.

### 2. draft-160 (drafted, interpretive)

**Question:** Why does Sybil wish Madeleine had accepted Mr. Carrington?

**Rank of the source chunk:** bm25 1, dense 54, bm25+dense 16, descriptors 2, dense+descriptors 2, all 2

**Question descriptors:** regret over rejected suitor; wishing for different choice; concern for friend's happiness; unfulfilled romantic potential; second-guessing past decisions

**Chunk descriptors:** despair and wish for death; emotional breakdown and tears; comforting a distressed friend; self-reproach and regret; concern for another's fatigue; insistence on staying together; decision against marriage; advocating for a different suitor

**Source chunk** (henry-adams_democracy.epub, chunk 244, chapter XII):

> “Oh, what a vile thing life is!” she cried, throwing up her arms with a gesture of helpless rage and despair. “Oh, how I wish I were dead! how I wish the universe were annihilated!” and she flung herself down by Sybil’s side in a frenzy of tears.
>
> Sybil, who had watched all this exhibition in silence, waited quietly for the excitement to pass. There was little to say. She could only soothe. After the paroxysm had exhausted itself Madeleine lay quiet for a time, until other thoughts began to disturb her. From reproaching herself about Ratcliffe she went on to reproach herself about Sybil, who really looked worn and pale, as though almost overcome by fatigue.
>
> “Sybil,” said she, “you must go to bed at once. You are tired out. It was very wrong in me to let you sit up so late. Go now, and get some sleep.”
>
> “I am not going to bed till you do, Maude!” replied Sybil, with quiet obstinacy.
>
> “Go, dear! it is all settled. I shall not marry Mr. Ratcliffe. You need not be anxious about it anymore.”
>
> “Are you very unhappy?”
>
> “Only very angry with myself. I ought to have taken Mr. Carrington’s advice sooner.”
>
> “Oh, Maude!” exclaimed Sybil, with a sudden explosion of energy; “I wish you had taken him!”
>
> This remark roused Mrs. Lee to new interest: “Why, Sybil,” said she, “surely you are not in earnest?”
>
> “Indeed, I am,” replied Sybil, very decidedly. “I know you think I am in love with Mr. Carrington myself, but I’m not. I would a great deal rather have him for a brother-in-law, and he is so much the nicest man you know, and you could help his sisters.”

**Cause:** B, idea named: "advocating for a different suitor" names what Sybil wants.

### 3. draft-178 (drafted, interpretive)

**Question:** Why does Martin doubt that his poetry can lift him out of the crowd?

**Rank of the source chunk:** bm25 45, dense 13, bm25+dense 7, descriptors 2, dense+descriptors 2, all 2

**Question descriptors:** self-doubt about artistic merit; fear of being ordinary; desire for distinction through art; questioning poetry's transformative power; anxiety over anonymity

**Chunk descriptors:** fear of being lost in the crowd; feeling trapped by routine; doubt about poetic talent; rejection by publishers; poems seen as uninspired; conflict between art and livelihood; cynicism about turning ideas into business; resignation to sinking into mediocrity

**Source chunk** (hjalmar-soderberg_martin-bircks-youth_charles-wharton-stork.epub, chunk 122, chapter XIV):

> He felt that he would eventually be lost in the multitude. He could not escape the thought that he was at bottom like all the rest; and whether this was his rightful fate, or whether he was too exceptional to be effective among exceptions, he felt only that routine held him every day more tightly a prisoner and that he was going to be lost in the crowd. And the other thing﻿—his poetry; what was that and whither could it lead? Once when he had needed money he had collected a bundle of his poems and gone around to the publishers. A couple of them had wanted to print the volume but none had been willing to pay anything. “No,” he had answered very seriously, “do not count on my ambition!” When he had come home he had looked through these verses again; and again, as so many times before, he had found them uninspired and empty. Most of them were written so as to be sold at once to a magazine and showed that they were so written. And he said to himself, “How absurd it is for a man to make a business of ideas when he has no sure means of subsistence! As clever as the way the minister at a funeral sermon transforms the dead man’s means of livelihood into a mission in life. But existence knows how briskly and mercilessly to transform a mission in life into a means of livelihood for a man with no income. Yet supposing this should be a real means of livelihood﻿—but no, it won’t be; distaste and weariness will come, one will tire of the whole thing and sink back, down into the crowd.

**Cause:** B, idea named: "doubt about poetic talent" names the feeling.

### 4. draft-195 (drafted, factual)

**Question:** What was the weather when Dickson woke in Mrs. Morran's cottage at Dalquharter?

**Rank of the source chunk:** bm25 2, dense 19, bm25+dense 5, descriptors 5, dense+descriptors 2, all 1

**Question descriptors:** weather upon waking; morning conditions; cottage setting; rural awakening; atmospheric start

**Chunk descriptors:** waking to rain; regaining composure; fear and anxiety; risking for a whim; doubting decision; feeling overwhelmed; being seen by someone; unexpected visitor

**Source chunk** (john-buchan_huntingtower.epub, chunk 142, chapter VIII: How a Middle-Aged Crusader Accepted a Challenge):

> He woke between nine and ten to the sound of rain lashing against the garret window. As he picked his way out of the mazes of sleep and recovered the skein of his immediate past, he found to his disgust that he had lost his composure. All the flock of fears that had left him when, on the top of the Glasgow tramcar, he had made the great decision had flown back again and settled like black crows on his spirit. He was running a horrible risk and all for a whim. What business had he to be mixing himself up in things he did not understand? It might be a huge mistake, and then he would be a laughing stock; for a moment he repented his telegram to Mr. Caw. Then he recanted that suspicion; there could be no mistake, except the fatal one that he had taken on a job too big for him. He sat on the edge of his bed and shivered, with his eyes on the grey drift of rain. He would have felt more stouthearted had the sun been shining.
>
> He shuffled to the window and looked out. There in the village street was Dobson, and Dobson saw him. That was a bad blunder, for his reason told him that he should have kept his presence in Dalquharter hid as long as possible.
>
> There was a knock at the cottage door, and presently Mrs. Morran appeared.
>
> “It’s the man frae the inn,” she announced. “He’s wantin’ a word wi’ ye. Speakin’ verra ceevil, too.”

**Cause:** A, action named: "waking to rain" names the moment and the weather.

### 5. draft-196 (drafted, interpretive)

**Question:** Why did the Die-Hards move quietly while bringing up supplies?

**Rank of the source chunk:** bm25 2, dense 80, bm25+dense 4, descriptors 1, dense+descriptors 3, all 2

**Question descriptors:** stealthy movement; transporting supplies; avoiding detection; military tactics; quiet logistics

**Chunk descriptors:** climbing a steep gulley; using a rope to ascend; stealthy movements; transporting supplies; reaching a concealed grassy patch; hidden by hazel thicket; group of companions; guided by a leader

**Source chunk** (john-buchan_huntingtower.epub, chunk 157, chapter VIII: How a Middle-Aged Crusader Accepted a Challenge):

> “Up here,” he commanded. “It was Mr. Heritage that fund this road.”
>
> Dickson and his guide squeezed themselves between the mass and the cliff up a spout of stones, and found themselves in an upper storey of the gulley, very steep but practicable even for one who was no cragsman. This in turn ran out against a wall up which there led only a narrow chimney. At the foot of this were two of the Die-Hards, and there were others above, for a rope hung down by the aid of which a package was even now ascending.
>
> “That’s the top,” said Dougal, pointing to the rim of sky, “and that’s the last o’ the supplies.” Dickson noticed that he spoke in a whisper, and that all the movements of the Die-Hards were judicious and stealthy. “Now, it’s your turn. Take a good grip o’ the rope, and ye’ll find plenty holes for your feet. It’s no more than ten yards and ye’re well held above.”
>
> Dickson made the attempt and found it easier than he expected. The only trouble was his pack and waterproof, which had a tendency to catch on jags of rock. A hand was reached out to him, he was pulled over the edge, and then pushed down on his face.
>
> When he lifted his head Dougal and the others had joined him and the whole company of the Die-Hards was assembled on a patch of grass which was concealed from the landward view by a thicket of hazels. Another, whom he recognised as Heritage, was coiling up the rope.

**Cause:** A, action named: "stealthy movements" and "transporting supplies" name both parts of the question.

### 6. draft-199 (drafted, factual)

**Question:** Who climbed over the parapet first?

**Rank of the source chunk:** bm25 4, dense 83, bm25+dense 11, descriptors 1, dense+descriptors 11, all 5

**Question descriptors:** climbing over a parapet; first to climb; order of climbing; parapet crossing; initial climber

**Chunk descriptors:** climbing over a parapet; transporting guns and ammunition; struggling with physical limitations; planning a defensive strategy; barricading entry points; anticipating an attack; using electric torches; preparing for a siege

**Source chunk** (john-buchan_huntingtower.epub, chunk 249, chapter XIV: The Second Battle of the Cruives):

> Saskia ascended first, and had no difficulty in pulling herself over the parapet. Then came the guns and ammunition, and then the one-armed Sime, who turned out to be an athlete. But it was no easy matter getting up the last three. Sir Archie anathematised his frailties. “Nice old crock to go tiger-shootin’ with,” he told the Princess. “But set me to something where my confounded leg don’t get in the way, and I’m still pretty useful!” Dougal, mopping his brow with the rag he called his handkerchief, observed sourly that he objected to going scouting with a herd of elephants.
>
> Once indoors his spirits rose. The party from the Mains had brought several electric torches and the one lamp was presently found and lit. “We can’t count on the polis,” Dougal announced, “and when the foreigners is finished wi’ the Tower they’ll come on here. If no’, we must make them. What is it the sodgers call it? Forcin’ a battle? Now see here! There’s the two roads into this place, the back door and the verandy, leavin’ out the front door which is chained and lockit. They’ll try those two roads first and we must get them well barricaded in time. But mind, if there’s a good few o’ them, it’ll be an easy job to batter in the front door or the windies, so we maun be ready for that.”

**Cause:** A, action named: "climbing over a parapet" is the action in the question, in almost the same words.

### 7. draft-302 (drafted, factual)

**Question:** What did the drunken man call Otto?

**Rank of the source chunk:** bm25 1, dense 37, bm25+dense 4, descriptors 5, dense+descriptors 4, all 1

**Question descriptors:** drunken man's insult; name-calling incident; confrontation while intoxicated; verbal abuse; question about spoken words

**Chunk descriptors:** confrontation between strangers; disguised royalty; drunken aggression; social class tension; remorse and fear; demand for respect; accusation of lying; hidden identity revealed

**Source chunk** (robert-louis-stevenson_prince-otto.epub, chunk 35, chapter IV: In Which the Prince Collects Opinions by the Way):

> The Prince was vexed out of his self-possession. “Since you know me,” he said, “it is unnecessary we should ride together. I will precede you, if you please.” And he was about to set spur to the grey mare, when the half-drunken fellow, reaching over, laid his hand upon the rein.
>
> “Hark you,” he said, “prince or no prince, that is not how one man should conduct himself with another. What! You’ll ride with me incog. and set me talking! But if I know you, you’ll preshede me, if you please! Spy!” And the fellow, crimson with drink and injured vanity, almost spat the word into the Prince’s face.
>
> A horrid confusion came over Otto. He perceived that he had acted rudely, grossly presuming on his station. And perhaps a little shiver of physical alarm mingled with his remorse, for the fellow was very powerful and not more than half in the possession of his senses. “Take your hand from my rein,” he said, with a sufficient assumption of command; and when the man, rather to his wonder, had obeyed: “You should understand, sir,” he added, “that while I might be glad to ride with you as one person of sagacity with another, and so receive your true opinions, it would amuse me very little to hear the empty compliments you would address to me as Prince.”
>
> “You think I would lie, do you?” cried the man with the bottle, purpling deeper.
>
> “I know you would,” returned Otto, entering entirely into his self-possession. “You would not even show me the medal you wear about your neck.” For he had caught a glimpse of a green ribbon at the fellow’s throat.

**Cause:** A, action named: "drunken aggression" names the situation.

### 8. draft-312 (drafted, interpretive)

**Question:** While fleeing his pursuers through the dark passage, why does the narrator find some comfort in being able to jump again?

**Rank of the source chunk:** bm25 27, dense 16, bm25+dense 4, descriptors 2, dense+descriptors 1, all 1

**Question descriptors:** fleeing through dark passage; finding comfort in jumping; regaining ability to jump; escaping pursuers; relief in regained mobility

**Chunk descriptors:** desperate escape; striking ground with jar; enemies roused quickly; barely escaping; jumping to gain freedom; reluctance to recall; staggering into daylight; extreme fatigue and sleep

**Source chunk** (s-fowler-wright_the-world-below.epub, chunk 53, chapter IX: The Tunnel of Fear):

> There was no relief on this side. The jar with which I struck the ground roused my enemies with such celerity that I barely escaped them. As I ran I thought I had gained nothing, till I realised that if I were hard pressed I could always win a moment’s freedom, or a fresh start, if I jumped again.
>
> It was not much, but it was something.
>
> Of the rest of that passage I do not wish to write in detail. I do not wish to recall it.
>
> It is enough that the time came when a point of light showed in the distance, and when I staggered into the daylight. Of the scene that lay before me, I was not clearly conscious. I was at the utmost point of fatigue of nerve and body. I lay down and slept till the day﻿—which now covered a period of more than four times that to which I was accustomed﻿—was sinking toward sunset.

**Cause:** A, action named: "desperate escape" and "jumping to gain freedom" name the action.

### 9. draft-316 (drafted, interpretive)

**Question:** Why does the speaker accept the decision to destroy the narrator?

**Rank of the source chunk:** bm25 6, dense 22, bm25+dense 1, descriptors 1, dense+descriptors 1, all 1

**Question descriptors:** accepting a destructive decision; questioning motives for compliance; submission to authority; internal conflict over fate; resignation to an outcome

**Chunk descriptors:** debating severity of punishment; comparing legal systems; questioning motives behind laws; discussing state control; considering individual conduct; evaluating harshness of laws; accepting a harsh decision; dismissing possibility of unintended fate

**Source chunk** (s-fowler-wright_the-world-below.epub, chunk 219, chapter XXVII: The Verdict):

> “But your third point is of a different quality. To consider it fully would take more time than is now available, and we might all be involved in a common fate the while I should do so. It appears to me that there is force in your contention that the fate to which you have been condemned has an even greater severity than the harshness of your own laws, for which they have condemned you. I am not sure that this is so, but it is at least a plausible and confusing argument. I have endeavoured to consider it from their standpoint, and I think that their reply would be that there is no point in the comparison, because they have acted from different motives, and with different intentions. Your laws are designed to produce certain courses of conduct in your individual citizens, to repress tendencies which might be subversive of the State as it is organised, and as you were content to continue it; you endeavoured (we may hope) to use no more harshness than you considered that these objects required. They have no such objects in view. They do not make you examples to others, nor design to coerce you into observing any rules of future conduct. They regard you as having a mentality so base that it should be destroyed entirely. But you say that they may not have intended that this fate should fall upon you. I think that this is less than possible, for, having heard your arguments, I accept their decision very heartily.”

**Cause:** B, idea named: "accepting a harsh decision" names the point of a long argument.

### 10. draft-330 (drafted, factual)

**Question:** What did Dr. Cairn do to the Book of Thoth?

**Rank of the source chunk:** bm25 4, dense 23, bm25+dense 6, descriptors 10, dense+descriptors 3, all 3

**Question descriptors:** actions involving a sacred text; altering an ancient manuscript; consequences of tampering with knowledge; destruction or modification of a book; mystical repercussions of an act

**Chunk descriptors:** destroying a magical book; removing supernatural armor; fear of an uncontrollable servant; creeping to a barn at dawn; discovering a loose padlock; smell of burning flesh; ending a witch's lineage; father and son investigating

**Source chunk** (sax-rohmer_brood-of-the-witch-queen.epub, chunk 247, chapter XXXI: The Book of Thoth):

> “Relock the door!” came the cry.
>
> Robert Cairn reclosed the door, snapped the padlock fast, and began to fumble with the skeleton keys with which they had come provided. He discovered that to reclose the padlock was quite as difficult as to open it. His hands were trembling too; he was all anxiety to see what had taken place behind him. So that when at last a sharp click told of the task accomplished, he turned in a flash and saw his father placing tufts of grass upon a charred patch from which a faint haze of smoke still arose. He walked over and joined him.
>
> “What have you done, sir?”
>
> “I have robbed him of his armour,” replied the doctor, grimly. His face was very pale, his eyes were very bright. “I have destroyed the Book of Thoth!”
>
> “Then, he will be unable﻿—”
>
> “He will still be able to summon his dreadful servant, Rob. Having summoned him once, he can summon him again, but﻿—”
>
> “Well, sir?”
>
> “He cannot control him.”
>
> “Good God!”
>
> That night brought no repetition of the uncanny attack; and in the grey half light before the dawn, Dr. Cairn and his son, themselves like two phantoms, again crept across the field to the barn.
>
> The padlock hung loose in the ring.
>
> “Stay where you are, Rob!” cautioned the doctor.
>
> He gently pushed the door open﻿—wider﻿—wider﻿—and looked in. There was an overpowering odour of burning flesh. He turned to Robert, and spoke in a steady voice.
>
> “The brood of the Witch-Queen is extinct!” he said.

**Cause:** A, action named: "destroying a magical book" names the event without the name of the book.

### 11. hand-003 (hand, interpretive)

**Question:** Why did Roger expect a secret door theory unreal?

**Rank of the source chunk:** bm25 1, dense 16, bm25+dense 4, descriptors 1, dense+descriptors 3, all 3

**Question descriptors:** questioning plausibility of hidden passage; doubting concealed entrance idea; skepticism toward covert doorway concept; assessing likelihood of secret access; evaluating credibility of hidden door

**Chunk descriptors:** searching for hidden passages; examining walls and panels; investigating possible secret chambers; checking for hollow sounds; considering wall thickness; looking at house exterior; dismissing secret door theory; recent occupants unfamiliar with house

**Source chunk** (anthony-berkeley_the-layton-court-mystery.epub, chunk 114, chapter XII: Hidden Chambers and What-Nots):

> “Right-ho,” said Alec, beginning to scrutinise the fireplace wall with great earnestness.
>
> Roger made his way out into the hall and thence to the drawing room. The dividing wall between that room and the library was covered with paper, and one or two china cabinets stood against it. After a cursory peep or two behind these, Roger mentally wrote that wall off, at any rate, as blameless. The storeroom, similarly, was so full up with trunks and lumber as to be out of the question.
>
> Roger returned to the library, to find Alec industriously tapping panels.
>
> “I say,” said the latter, “several of these panels sound hollow.”
>
> “Well, there’s no way through either into the drawing room or the storeroom, I’m convinced,” Roger remarked, closing the door behind him. “So that I don’t think it’s much use trying those walls haphazard.”
>
> Alec paused. “What about a secret chamber, though? That wouldn’t necessarily need a way straight through. It might come out anywhere.”
>
> “I thought of that. But the walls aren’t thick enough. They’re only about eighteen inches through. No, let’s go and have a look at it from the outside. There might possibly be some way into the garden.”
>
> They went out through the open windows and contemplated the redbrick walls attentively.
>
> “Doesn’t look very hopeful, does it?” said Alec.
>
> “I’m afraid not,” Roger admitted. “No, I fear that the secret-door theory falls to the ground. I thought it would somehow.”
>
> “Oh? Why?”
>
> “Well, this house doesn’t belong to the Stanworths, you see, and they’ve only been here a month or so. I don’t suppose they’d know anything about secret passages, even if there were any.”

**Cause:** B, idea named: "dismissing secret door theory" names the conclusion. It could also be group A.

### 12. hand-005 (hand, interpretive)

**Question:** Why did Marguerite stay perfectly still and wait in the darkness instead of crying out or moving to help?

**Rank of the source chunk:** bm25 8, dense 13, bm25+dense 3, descriptors 4, dense+descriptors 1, all 1

**Question descriptors:** fear-induced paralysis; hiding in darkness; suppressed cry for help; inaction during distress; waiting in silence

**Chunk descriptors:** ardent expectation; courage under pressure; presence of mind; waiting in darkness; silent support; passionate love; enemy overcome; triumphant emergence

**Source chunk** (baroness-orczy_the-elusive-pimpernel.epub, chunk 313, chapter XXXV: Marguerite):

> As he reentered the large room, she was standing beside the table, with one dainty hand resting against the back of the chair, her whole graceful figure bent forward as if in an agony of ardent expectation.
>
> Never for an instant, in that supreme moment when his precious life was at stake, did she waver in courage or presence of mind. From the moment that he jumped up and took the candlesticks in his hands, her sixth sense showed her as in a flash what he meant to do and how he would wish her to act.
>
> When the room was plunged in darkness she stood absolutely still; when she heard the scuffle on the floor she never trembled, for her passionate heart had already told her that he never meant to deliver that infamous letter into his enemies’ hands. Then, when there was the general scramble, when the soldiers rushed away, when the room became empty and Chauvelin alone remained, she shrank quietly into the darkest corner of the room, hardly breathing, only waiting.﻿ ﻿… Waiting for a sign from him!
>
> She could not see him, but she felt the beloved presence there, somewhere close to her, and she knew that he would wish her to wait.﻿ ﻿… She watched him silently﻿ ﻿… ready to help if he called﻿ ﻿… equally ready to remain still and to wait.
>
> Only when the helpless body of her deadly enemy was well out of the way did she come from out the darkness, and now she stood with the full light of the lamp illumining her ruddy golden hair, the delicate blush on her cheek, the flame of love dancing in her glorious eyes.

**Cause:** A, action named: "waiting in darkness" names what Marguerite does.

### 13. hand-008 (hand, interpretive)

**Question:** Why did Phorenice set herself up as a Goddess before the common people?

**Rank of the source chunk:** bm25 1, dense 85, bm25+dense 12, descriptors 8, dense+descriptors 4, all 3

**Question descriptors:** self-deification; power over common people; religious manipulation; claiming divine status; control through worship

**Chunk descriptors:** riding a mammoth; sacrificial smell; private conversation; recounting an attack; praising a rebel; withholding sacred commands; empress's loneliness; questioning divine status

**Source chunk** (c-j-cutcliffe-hyne_the-lost-continent.epub, chunk 160, chapter X: A Wooing):

> So I led this lovely sinful woman back to the huge red mammoth which stood there tamely in waiting, and the smell of the sacrifice came after us as we walked. She mounted the stair to the golden castle on the shaggy beast’s back, and bade me mount also and take seat beside her. But the place of the fan-girl behind was empty, and what we said as we rode back through the streets there was none to overhear.
>
> She was eager to know what had befallen me after the attack on the gate, and I told her the tale, laying stress on the worthiness of Nais, and uttering an opinion that with care the girl might be won back to allegiance again. Only the commands that Zaemon laid upon me when he and I spoke together in the sacred tongue, did I withhold, as it is not lawful to repeat these matters save only in the High Council of the Priests itself as they sit before the Ark of the Mysteries.
>
> “You seem to have an unusual kindliness for this rebel Nais,” said Phorenice.
>
> “She showed herself to me as more clever and thoughtful than the common herd.”
>
> “Ay,” she answered, with a sigh that I think was real enough in its way, “an Empress loses much that meaner woman gets as her common due.”
>
> “In what particular?”
>
> “She misses the honest wooing of her equals.”
>
> “If you set up for a Goddess﻿—” I said.
>
> “Pah! I wish to be no Goddess to you, Deucalion. That was for the common people; it gives me more power with them; it helps my schemes. All you Seven higher priests know that trick of calling down the fire, and it pleased me to filch it. Can you not be generous, and admit that a woman may be as clever in finding out these natural laws as your musty elder priests?”

**Cause:** B, idea named: "questioning divine status" touches the subject. A weak match.

### 14. hand-033 (hand, interpretive)

**Question:** Why does Otto feel he should abdicate?

**Rank of the source chunk:** bm25 1, dense -, bm25+dense 13, descriptors 3, dense+descriptors 8, all 2

**Question descriptors:** feeling unworthy of leadership; questioning one's right to rule; sense of personal inadequacy; considering stepping down from power; doubting ability to govern

**Chunk descriptors:** debate about political authority; criticism of a writer; conflicting ideological views; questioning fitness for leadership; revolutionary unrest; contemplating abdication; ridicule of formal resignation; burden of princely duty

**Source chunk** (robert-louis-stevenson_prince-otto.epub, chunk 49, chapter I: What Happened in the Library):

> “Now I wonder in what diseased imagination,” Gotthold said, “that preposterous monster saw the light of day?”
>
> “It was one of your own trade﻿—a writer: one Roederer,” said Otto.
>
> “Roederer! an ignorant puppy!” cried the librarian.
>
> “You are ungrateful,” said Otto. “He is one of your professed admirers.”
>
> “Is he?” cried Gotthold, obviously impressed. “Come, that is a good account of the young man. I must read his stuff again. It is the rather to his credit, as our views are opposite. The east and west are not more opposite. Can I have converted him? But no; the incident belongs to Fairyland.”
>
> “You are not then,” asked the Prince, “an authoritarian?”
>
> “I? God bless me, no!” said Gotthold. “I am a red, dear child.”
>
> “That brings me then to my next point, and by a natural transition. If I am so clearly unfitted for my post,” the Prince asked; “if my friends admit it, if my subjects clamour for my downfall, if revolution is preparing at this hour, must I not go forth to meet the inevitable? should I not save these horrors and be done with these absurdities? in a word, should I not abdicate? Oh, believe me, I feel the ridicule, the vast abuse of language,” he added, wincing, “but even a principulus like me cannot resign; he must make a great gesture, and come buskined forth, and abdicate.”

**Cause:** B, idea named: "contemplating abdication" and "questioning fitness for leadership" name the idea.

## Found by dense, not by descriptors (20 questions)

### 1. draft-032 (drafted, factual)

**Question:** Who is the young girl walking with Marguerite?

**Rank of the source chunk:** bm25 1, dense 1, bm25+dense 1, descriptors -, dense+descriptors 5, all 1

**Question descriptors:** young girl walking; companion of Marguerite; identity of child; walking together; unnamed female youth

**Chunk descriptors:** animated conversation between two women; reassurance about a loved one's safety; fear of kidnapping in broad daylight; rescue from the guillotine; relief after danger; pointing out a man among friends; contrast between queenlike and girlish figures; lingering trauma from past suffering

**Source chunk** (baroness-orczy_the-elusive-pimpernel.epub, chunk 37, chapter IV: The Richmond Gala):

> Just now she was talking animatedly with the young girl who was walking beside her, and laughing merrily the while:
>
> “Nay! we’ll find your Paul, never fear! Lud! child, have you forgotten he is in England now, and that there’s no fear of his being kidnapped here on the green in broad daylight.”
>
> The young girl gave a slight shudder and her childlike face became a shade paler than before. Marguerite took her hand and gave it a kindly pressure. Juliette Marny, but lately come to England, saved from under the very knife of the guillotine, by a timely and daring rescue, could scarcely believe as yet that she and the man she loved were really out of danger.
>
> “There is Monsieur Déroulède,” said Marguerite after a slight pause, giving the young girl time to recover herself and pointing to a group of men close by. “He is among friends, as you see.”
>
> They made such a pretty picture, these two women, as they stood together for a moment on the green with the brilliant September sun throwing golden reflections and luminous shadows on their slender forms. Marguerite, tall and queenlike in her rich gown, and costly jewels, wearing with glorious pride the invisible crown of happy wifehood: Juliette, slim and girlish, dressed all in white, with a soft, straw hat on her fair curls, and bearing on an otherwise young and childlike face, the hard imprint of the terrible sufferings she had undergone, of the deathly moral battle her tender soul had had to fight.

**Cause:** C, names lost: the question kept "Marguerite" in one descriptor, but no descriptor of the passage has the name. The rest fit any girl on a walk.

### 2. draft-038 (drafted, factual)

**Question:** Who is speaking to Sir Percy in this passage?

**Rank of the source chunk:** bm25 41, dense 9, bm25+dense 15, descriptors -, dense+descriptors 22, all 17

**Question descriptors:** identifying speaker in dialogue; conversation with Sir Percy; question about character interaction; seeking speaker's identity; dialogue attribution

**Chunk descriptors:** accusation of being a paid spy; threat of public exposure; writing a compromising letter; witnesses to the act; payment for information; denial of authorship; political intrigue; coercion and manipulation

**Source chunk** (baroness-orczy_the-elusive-pimpernel.epub, chunk 241, chapter XXVI: The Terms of the Bargain):

> “Nay, Monsieur﻿ ﻿… er﻿ ﻿… Chaubertin,” quoth Blakeney lightly, “I have no doubt that you and your colleagues are past masters in the graceful art of mud-throwing.﻿ ﻿… But pardon me﻿ ﻿… er.﻿ ﻿… I was interrupting you.﻿ ﻿… Continue, Monsieur﻿ ﻿… continue, I pray. ’Pon my honour, the matter is vastly diverting.”
>
> “Nay, sir, after the publication of this diverting epistle, meseems your honour will cease to be a marketable commodity.”
>
> “Undoubtedly, sir,” rejoined Sir Percy, apparently quite unruffled, “pardon a slip of the tongue﻿ ﻿… we are so much the creatures of habit.﻿ ﻿… As you were saying﻿ ﻿… ?”
>
> “I have but little more to say, sir.﻿ ﻿… But lest there should even now be lurking in your mind a vague hope that, having written this letter, you could easily in the future deny its authorship, let me tell you this: my measures are well taken, there will be witnesses to your writing of it.﻿ ﻿… You will sit here in this room, unfettered, uncoerced in any way, and the money spoken of in the letter will be handed over to you by my colleague, after a few suitable words spoken by him, and you will take the money from him, Sir Percy﻿ ﻿… and the witnesses will see you take it after having seen you write the letter﻿ ﻿… they will understand that you are being paid by the French government for giving information anent royalist plots in this country and in England﻿ ﻿… they will understand that your identity as the leader of that so-called band is not only known to me and to my colleague, but that it also covers your real character and profession as the paid spy of France.”

**Cause:** C, names lost: the question kept "Sir Percy" in one descriptor, but no descriptor of the passage has the name. The rest describe the form of the question ("identifying speaker in dialogue"), not the scene.

### 3. draft-078 (drafted, factual)

**Question:** Who helped Sefton recover from his illness in Calabria?

**Rank of the source chunk:** bm25 2, dense 1, bm25+dense 1, descriptors 11, dense+descriptors 1, all 1

**Question descriptors:** recovery from illness; assistance during sickness; healing in southern Italy; support in convalescence; caregiver during recovery

**Chunk descriptors:** broken engagement story; illness during travel; recovery through folk medicine; solitary journey in remote region; bandit history of area; harsh travel conditions; fever and near death; healing by local wise woman

**Source chunk** (catherine-louisa-pirkis_a-bride-of-a-summers-day.epub, chunk 131, chapter XVIII):

> Sefton’s story, told in short, abrupt sentences, and with as little detail as possible, was, after all, nothing more than the old one of plighted faith and broken troth, that the world has heard so often.
>
> It dated eighteen months back, when Captain Culvers had returned with his regiment from India. He had arrived in England in the middle of a bleak English March, and had been advised by his doctors not to attempt to face it in his enfeebled state of health, but to start at once for the south of Europe. Accordingly, with a brother officer, he had set off on a tour through south Italy, intending to make Naples his headquarters, and thence diverge a little out of the beaten track of the tourist into less frequented regions. At Naples, however, his brother officer had caught the Neapolitan fever, and, after a time, had been compelled to return to England. So Sefton continued his excursions without companionship. After scouring the Abruzzi, he had diverged into Calabria, and, in spite of bad roads, miserable inns, and fever in all directions, had penetrated into the mountainous region of La Sila.
>
> And here, in the heart of the country where the bandit, “Peter the Calabrian,” self-styled “Emperor of the Mountains, and King of the Woods,” had held alike his camp and his court, and where Peter’s descendants and representatives lead as marauding and indolent a life as modern Italian civilisation permits, Sefton fell ill with fever, and went nigh to losing his life. His quarters were a miserable hut﻿—miscalled inn﻿—on the edge of the forest whence Peter and his co-marauders used to emerge to strike terror into the heart of wayfarers. There was no doctor within twenty miles﻿—a distance doubled by the rocky roads. The people of the inn, therefore, called in to his aid the wise woman of the place﻿—a certain Francesca Xardez, who, with remedies assuredly not to be found in any modern pharmacopoeia, brought him back to health.

**Cause:** C, names lost: "Sefton" and "Calabria" were lost. A near miss, at rank 11.

### 4. draft-079 (drafted, factual)

**Question:** Where did Ida write the note to her father?

**Rank of the source chunk:** bm25 14, dense 4, bm25+dense 5, descriptors 29, dense+descriptors 2, all 3

**Question descriptors:** writing a note; addressing a father; location of writing; communication with parent; note creation

**Chunk descriptors:** secret journey planning; church meeting; hurried note to father; disguised travel; avoiding detection; train departure; escape to South Italy; clandestine arrangements

**Source chunk** (catherine-louisa-pirkis_a-bride-of-a-summers-day.epub, chunk 146, chapter XIX):

> It was in the church of “Saint Mary, Star of the Sea,” that Ida, tearing a leaf from her notebook, had written the hurried line to her father which Pippo had carried to Glynde Lodge.
>
> There, too, they had arranged the successive steps of their journey. Ida would travel alone to London, leaving by a train from Hastings station, not Saint Leonard’s, where her maid was awaiting her. An excursion train, Francesca said, left in an hour or so, and in the crowd and hurry that usually attends the departure of such a train, it was not likely that the quietly-dressed young lady would attract attention.
>
> Once in London, with a thick veil, a long cloak, and﻿—necessary item!﻿—a full purse, no difficulties in the way of a journey to South Italy had need to be anticipated.

**Cause:** C, names lost: "Ida" was lost. The passage has "hurried note to father", but the question descriptors are too general.

### 5. draft-085 (drafted, factual)

**Question:** What does Costigan say he cannot do until Clio's ether-wall switch is closed?

**Rank of the source chunk:** bm25 1, dense 7, bm25+dense 2, descriptors -, dense+descriptors 20, all 5

**Question descriptors:** cannot act until switch closed; waiting for ether-wall switch; condition for action; ether-wall switch closure; inability before switch closed

**Chunk descriptors:** Disabling an enemy's senses; Escaping from confinement; Coordinating a rescue; Using advanced technology; Navigating a hostile environment; Avoiding detection; Preparing for combat; Teamwork under pressure

**Source chunk** (e-e-smith_triplanetary.epub, chunk 143, chapter VIII: In Roger’s Planetoid):

> “Yes﻿—break his eye-lenses and his eardrums and he’ll stop whatever he’s doing and send out distress calls.﻿ ﻿… Got ’em both. Now what?”
>
> “Open my door﻿—the shield switch is to the right.”
>
> Costigan’s door flew open and the Triplanetary captain leaped into the room.
>
> “Now for our armor!” he cried.
>
> “Not yet!” snapped Costigan. He was standing rigid, goggled eyes staring immovably at a spot on the ceiling. “I can’t move a millimeter until you’ve closed Clio’s ether-wall switch. If I take this ray off it for a second we’re sunk. Five floors up, straight ahead down a corridor﻿—fourth door on right. When you’re at the switch you’ll feel my ray on your watch. Snap it up!”
>
> “Right,” and the captain leaped away at a pace to be equalled by few men of half his years.
>
> Soon he was back, and after Costigan had tested the ether-wall of the “bridal suite” to make sure that no warning signal from his desk or his servants could reach Roger within it, the two officers hurried away toward the room in which their space-armor was.
>
> “Too bad they don’t wear uniforms,” panted Bradley, short of breath from the many flights of stairs. “Might have helped some as disguise.”
>
> “I doubt it﻿—with so many robots around, they’ve probably got signals that we couldn’t understand anyway. If we meet anybody it’ll mean a battle. Hold it!” Peering through walls with his spy-ray, Costigan had seen two men approaching, blocking an intersecting corridor into which they must turn. “Two of ’em, a man and a robot﻿—the robot’s on your side. We’ll wait here, right at the corner﻿—when they round it take ’em!” and Costigan put away his goggles in readiness for strife.

**Cause:** D, detail left out: no descriptor of the passage mentions the ether-wall switch.

### 6. draft-101 (drafted, factual)

**Question:** In which city did Peregrine Tyss live?

**Rank of the source chunk:** bm25 1, dense 6, bm25+dense 2, descriptors -, dense+descriptors 13, all 3

**Question descriptors:** city of residence; location of home; urban setting; place of dwelling; municipal area

**Chunk descriptors:** social expectations of marriage; perceived eccentricity; bachelorhood and single life; wealth and modesty; family background and reputation; mysterious behavior; city life in Frankfurt; kindness to debtors

**Source chunk** (e-t-a-hoffmann_master-flea_george-soane.epub, chunk 5, chapter I: First Adventure):

> But if the fathers desired that the rich agreeable Mr. Peregrine should lay aside his horror of women and marry without more ado, the old bachelors, on the other hand, said that he did quite right to remain single, as his turn of mind was not suited to matrimony. It was unlucky, however, that at the phrase “turn of mind,” not a few made a very mysterious face, and upon close inquiry, gave it to be pretty plainly understood, that Mr. Peregrine Tyss was at times a little cracked. The numerous retailers of this opinion belonged chiefly to those who are firmly convinced that on the great highway of life, which is to be kept according to reason and prudence, the nose is the best guide, and who would rather put on blinkers than be led aside by any odorous shrub or blooming meadow that grows by the way. It was, however, true that Peregrine had many things about him which people could not comprehend.
>
> It has been already said that his father was a rich and respectable merchant; when to this is added that he owned a handsome house in the Horse Market, and that in this house, in the very same chamber where the little Peregrine had always received his Christmas boxes, the grownup Peregrine was now receiving them, there is no room to doubt that the place of the strange adventures to be narrated in this history is the celebrated city of Frankfurt am Main. Of his parents little more is to be told than that they were quiet honest folks, of whom no one could speak anything but good. The unbounded esteem which Mr. Tyss enjoyed upon ’Change he owed to two circumstances: he always speculated well and safely, gaining one sum after the other, while at the same time he never presumed, but remained modest as before, and made no boast of his wealth, which he showed merely by his haggling about nothing, and being indulgence itself towards insolvent debtors who had fallen into misfortune, even though it were deservedly.

**Cause:** C, names lost: "Peregrine Tyss" was lost; "city of residence" fits many passages.

### 7. draft-115 (drafted, interpretive)

**Question:** Why does Poltavo hesitate to speak openly with T. B. Smith?

**Rank of the source chunk:** bm25 3, dense 6, bm25+dense 3, descriptors -, dense+descriptors 13, all 3

**Question descriptors:** hesitation to speak openly; reluctance in conversation; fear of candid dialogue; withholding true thoughts; unease in communication

**Chunk descriptors:** betrayal and anger; private conversation request; taxicab summoned by signal; journey to police headquarters; regaining composure; pacing in thought; interrogation by detective; considering whether to confess

**Source chunk** (edgar-wallace_the-secret-house.epub, chunk 95, chapter X):

> “The treacherous dog!” he hissed, “to do this﻿—to me. But it shall not be, it shall not be, I tell you; this woman is more to me than you can imagine.” He struck his breast violently. “Can I speak with you privately?”
>
> “I thought you might wish to,” said T. B.
>
> He lifted his hand and made an almost imperceptible signal, and a taxicab which had stood on the opposite side of the road, and followed them slowly as they walked along Brakely Square, suddenly developed symptoms of activity, and came whirring across the road to the sidewalk.
>
> T. B. opened the door and Poltavo stepped in, the detective following. There was no need to give any instructions, and without any further order the cab whirled its way through the West End until it came to the arched entrance of Scotland Yard, and there the man alighted. By the time they had reached T. B.’s room, Poltavo had regained something of his self-possession. He walked up and down the room, his hands thrust into his pockets, his head sunk upon his breast.
>
> “Now,” said T. B., seating himself at his desk, “what would you like to say?”
>
> “There is much I would like to say,” said Poltavo, quietly, “and I am now considering whether it will be in my interest to tell all at this moment or whether it would be best that I should maintain my silence longer.”
>
> “Your silence in regard to Farrington I presume you are referring to,” suggested T. B. Smith easily; “perhaps I can assist you a little to unburden your mind.”

**Cause:** C, names lost: "Poltavo" and "T. B. Smith" were lost; "reluctance in conversation" fits many passages.

### 8. draft-158 (drafted, interpretive)

**Question:** Why does Lord Skye visit Mrs. Lee's parlour?

**Rank of the source chunk:** bm25 1, dense 2, bm25+dense 1, descriptors -, dense+descriptors 9, all 4

**Question descriptors:** social visit motives; parlour meeting purpose; character interaction reason; unexpected house call; private conversation intent

**Chunk descriptors:** casual dismissal of social event; seeking human company; delegating responsibilities; curiosity about upcoming ball; uncertainty about event details; playful social expectations; diplomatic etiquette and favors; lighthearted flirtation

**Source chunk** (henry-adams_democracy.epub, chunk 204, chapter XI):

> Lord Skye himself treated the whole affair with easy contempt. One afternoon he strolled into Mrs. Lee’s parlour and begged her to give him a cup of tea. He said he had got rid of his menagerie for a few hours by shunting it off upon the German Legation, and he was by way of wanting a little human society. Sybil, who was a great favourite with him, entreated to be told all about the ball, but he insisted that he knew no more than she did. A man from New York had taken possession of the Legation, but what he would do with it was not within the foresight of the wisest; from the talk of the young members of his Legation, Lord Skye gathered that the entire city was to be roofed in and forty millions of people expected, but his own concern in the affair was limited to the flowers he hoped to receive.
>
> “All young and beautiful women,” said he to Sybil, “are to send me flowers. I prefer Jacqueminot roses, but will accept any handsome variety, provided they are not wired. It is diplomatic etiquette that each lady who sends me flowers shall reserve at least one dance for me. You will please inscribe this at once upon your tablets, Miss Ross.”

**Cause:** C, names lost: "Lord Skye" and "Mrs. Lee" were lost; "social visit motives" fits many passages.

### 9. draft-166 (drafted, interpretive)

**Question:** Why does the speaker think Grizzlebeard should wear a sign saying 'This man believed' when he dies?

**Rank of the source chunk:** bm25 33, dense 1, bm25+dense 3, descriptors 97, dense+descriptors 1, all 1

**Question descriptors:** belief in something; public declaration of faith; death and legacy; mockery or irony; identity and conviction

**Chunk descriptors:** debating religious doctrine; fear of heresy; death and burial rites; superstition about ghosts; haunting a house; fear of the supernatural; ghost assigned to haunt elsewhere; skepticism toward clergy

**Source chunk** (hilaire-belloc_the-four-men.epub, chunk 101, chapter The First of November 1902):

> Myself. “There you go, Grizzlebeard, verbalising and confumbling, and chopping logic like the Fiend! exegetic and neo-scholastic, hypograstic, defibulating stuff! An end to true religion! Soft, old man, soft; the blessing over a coffin does no man any harm, and is a great solace to uneasy spirits. You are forever running into the very gate of heresy with your determinations. It is a bad and a feverish state you have fallen into. Make amends while you yet have time! Or perhaps when you come to die you shall have no candles round your coffin and no large black cloth over it spangled with silver tears, and no bishop to sprinkle it; nay, who knows, not even a monk nor a parish priest, nor so much as a humble little curate from the castle.
>
> “When death is on you, Grizzlebeard, I would have you write out in large black letters on a big white board, ‘This man believed,’ and hang it round your neck and so die. In this way there will be no error.
>
> The Worried Ghost
>
> “For errors are made in this matter I assure you, and one man, though secretly devout (he came from near my own farm), was by such an error buried anyhow and in common fashion with prayers only, so that he had to haunt Normans (as they called the house) on the Dial Post Road. And a job it was, I can tell you! For the people in that house feared ghosts, and when he walked, though he walked never so gently, they would give great bloodcurdling shrieks, such as threw him into a trembling and a sweat﻿—poor spirit!﻿—until the ghost-masters who set the uncomforted dead such tasks had mercy on him, and let him go haunt the Marine Parade at Worthing, where no man minded him.”

**Cause:** D, detail left out: no descriptor of the passage mentions the sign "This man believed".

### 10. draft-193 (drafted, interpretive)

**Question:** Why does Dougal feel that his holiday has been ruined?

**Rank of the source chunk:** bm25 1, dense 9, bm25+dense 1, descriptors -, dense+descriptors 20, all 2

**Question descriptors:** ruined holiday feelings; disappointment during vacation; unexpected negative event; personal frustration; loss of enjoyment

**Chunk descriptors:** Scout code of good deeds; Exhaustion from constant fighting; Glaswegian dialect and accent; Secretive conversation by the fire; Hiding from an armed pursuer; Spying from a tree; Tension and danger; Youthful resilience and cunning

**Source chunk** (john-buchan_huntingtower.epub, chunk 65, chapter IV: Dougal):

> “I’m glad to see you, Dougal,” he said pleasantly. “How are you all getting on?” And then, with a vague reminiscence of the Scouts’ code﻿—“Have you been minding to perform a good deed every day?”
>
> The Chieftain’s brow darkened.
>
> “ ‘Good deeds!’ ” he repeated bitterly. “I tell ye I’m fair wore out wi’ good deeds. Yon man Mackintosh tell’t me this was going to be a grand holiday. Holiday! Govey Dick! It’s been like a Setterday night in Main Street﻿—a’ fechtin’, fechtin’.”
>
> No collocation of letters could reproduce Dougal’s accent, and I will not attempt it. There was a touch of Irish in it, a spice of music-hall patter, as well as the odd lilt of the Glasgow vernacular. He was strong in vowels, but the consonants, especially the letter t, were only aspirations.
>
> “Sit down and let’s hear about things,” said Dickson.
>
> The boy turned his head to the still open back door, where Mrs. Morran could be heard at her labours. He stepped across and shut it. “I’m no’ wantin’ that auld wife to hear,” he said. Then he squatted down on the patchwork rug by the hearth, and warmed his blue-black shins. Looking into the glow of the fire, he observed, “I seen you two up by the Big Hoose the night.”
>
> “The devil you did,” said Heritage, roused to a sudden attention. “And where were you?”
>
> “Seven feet from your head, up a tree. It’s my chief hidy-hole, and Gosh! I need one, for Lean’s after me wi’ a gun. He got a shot at me two days syne.”

**Cause:** D, detail left out: no descriptor of the passage mentions the holiday.

### 11. draft-215 (drafted, interpretive)

**Question:** Why did John refuse to play the 'Areopagita' with Mr. Gaskell?

**Rank of the source chunk:** bm25 1, dense 4, bm25+dense 1, descriptors -, dense+descriptors 11, all 3

**Question descriptors:** refusal to perform; musical collaboration declined; personal conflict; unwillingness to participate; disagreement over piece

**Chunk descriptors:** renewing friendship; emotional reluctance; conversation about marriage; compliment on violin skill; request to play together; hidden Stradivarius; awkward excuse; fatigue as pretext

**Source chunk** (john-meade-falkner_the-lost-stradivarius.epub, chunk 83, chapter IX):

> He held out his hand frankly, and his voice trembled a little as he spoke﻿—partly perhaps from real emotion, but more probably from the feeling of reluctance which I have noticed men always exhibit to discovering any sentiment deeper than those usually deemed conventional in correct society. My brother was moved by his obvious wish to renew their former friendship, and grasped the proffered hand.
>
> There was a minute’s pause, and then the conversation was resumed, a little stiffly at first, but more freely afterwards. They spoke on many indifferent subjects, and Mr. Gaskell congratulated John on the prospect of his marriage, of which he had heard. As he at length rose up to take his departure, he said, “You must have practised the violin diligently of late, for I never knew anyone make so rapid progress with it as you have done. As I came along I was spellbound by your music. I never before heard you bring from the instrument so exquisite a tone: the chorded passages were so powerful that I believed there had been another person playing with you. Your Pressenda is certainly a finer instrument than I ever imagined.”
>
> My brother was pleased with Mr. Gaskell’s compliment, and the latter continued, “Let me enjoy the pleasure of playing with you once more in Oxford; let us play the ‘Areopagita.’ ”
>
> And so saying he opened the pianoforte and sat down.
>
> John was turning to take out the Stradivarius when he remembered that he had never even revealed its existence to Mr. Gaskell, and that if he now produced it an explanation must follow. In a moment his mood changed, and with less geniality he excused himself, somewhat awkwardly, from complying with the request, saying that he was fatigued.

**Cause:** C, names lost: "John", "Mr. Gaskell" and "Areopagita" were lost; "refusal to perform" is general.

### 12. draft-305 (drafted, factual)

**Question:** What did Otto do to the door that led to Seraphina's bedroom?

**Rank of the source chunk:** bm25 1, dense 1, bm25+dense 1, descriptors -, dense+descriptors 12, all 2

**Question descriptors:** action involving a door; bedroom access; interaction with entryway; modification to barrier; private room entrance

**Chunk descriptors:** royal couple walking through palace; tension between husband and wife; portrait of princess in hunting dress; locked door between bedrooms; princess requests another man's company; prince grants her freedom; unhappy marriage acknowledged; formal and strained conversation

**Source chunk** (robert-louis-stevenson_prince-otto.epub, chunk 99, chapter VI: The Prince Delivers a Lecture on Marriage, with Practical Illustrations of Divorce):

> “Have you brought me here to slay me?” she inquired.
>
> “I have brought you, madam, only to pass on,” replied Otto.
>
> Next they came to a library, where an old chamberlain sat half asleep. He rose and bowed before the princely couple, asking for orders.
>
> “You will attend us here,” said Otto.
>
> The next stage was a gallery of pictures, where Seraphina’s portrait hung conspicuous, dressed for the chase, red roses in her hair, as Otto, in the first months of marriage, had directed. He pointed to it without a word; she raised her eyebrows in silence; and they passed still forward into a matted corridor where four doors opened. One led to Otto’s bedroom; one was the private door to Seraphina’s. And here, for the first time, Otto left her hand, and stepping forward, shot the bolt.
>
> “It is long, madam,” said he, “since it was bolted on the other side.”
>
> “One was effectual,” returned the Princess. “Is this all?”
>
> “Shall I reconduct you?” he asking, bowing.
>
> “I should prefer,” she asked, in ringing tones, “the conduct of the Freiherr von Gondremark.”
>
> Otto summoned the chamberlain. “If the Freiherr von Gondremark is in the palace,” he said, “bid him attend the Princess here.” And when the official had departed, “Can I do more to serve you, madam?” the Prince asked.
>
> “Thank you, no. I have been much amused,” she answered.
>
> “I have now,” continued Otto, “given you your liberty complete. This has been for you a miserable marriage.”
>
> “Miserable!” said she.

**Cause:** C, names lost: "Otto" and "Seraphina" were lost. The passage has "locked door between bedrooms", but the question descriptors are too general.

### 13. draft-310 (drafted, interpretive)

**Question:** Why does the narrator find the poetry collection by Frédéric and Amélie uninteresting?

**Rank of the source chunk:** bm25 1, dense 1, bm25+dense 1, descriptors 17, dense+descriptors 2, all 1

**Question descriptors:** boredom with poetry collection; lack of interest in verses; uninspired literary work; dull collaborative writing; disappointment in poetic content

**Chunk descriptors:** private poetry collection; presentation copy; modest epigraph; dull and conscientious writing; collaborative authorship; aging together peacefully; jingling French rhymes; correcting joint proofs

**Source chunk** (robert-louis-stevenson_prince-otto.epub, chunk 242, chapter Bibliographical Postscript to Complete the Story):

> Bibliography still helps us with a further glimpse of our characters. I have here before me a small volume (printed for private circulation: no printer’s name; n.d.), Poésies par Frédéric et Amélie. Mine is a presentation copy, obtained for me by Mr. Bain in the Haymarket; and the name of the first owner is written on the flyleaf in the hand of Prince Otto himself. The modest epigraph﻿—“Le rime n’est pas riche”﻿—may be attributed, with a good show of likelihood, to the same collaborator. It is strikingly appropriate, and I have found the volume very dreary. Those pieces in which I seem to trace the hand of the Princess are particularly dull and conscientious. But the booklet had a fair success with that public for which it was designed; and I have come across some evidences of a second venture of the same sort, now unprocurable. Here, at least, we may take leave of Otto and Seraphina﻿—what do I say? of Frédéric and Amélie﻿—ageing together peaceably at the court of the wife’s father, jingling French rhymes and correcting joint proofs.

**Cause:** C, names lost: "Frédéric" and "Amélie" were lost. The theme matched, at rank 17.

### 14. draft-322 (drafted, factual)

**Question:** What time did St. Paul's chime when the narrator's pipe went out?

**Rank of the source chunk:** bm25 1, dense 1, bm25+dense 1, descriptors -, dense+descriptors 13, all 3

**Question descriptors:** time of church bells; narrator's pipe extinguishing; sound of chimes; moment of darkness; passage of time

**Chunk descriptors:** unexplained foul odor; persistent supernatural smell; sense of being followed; fear and disgust; attempt to fumigate; nervous tension; confronting the unknown; father-son conversation

**Source chunk** (sax-rohmer_brood-of-the-witch-queen.epub, chunk 44, chapter V: The Rustling Shadows):

> “St. Paul’s had just chimed the half-hour﻿—half-past ten﻿—when my pipe went out. Before I had time to re-light it, came the damnable smell again. At the moment nothing was farther from my mind, and I jumped up with an exclamation of disgust. It seemed to be growing stronger and stronger. I got my pipe alight quickly. Still I could smell it; the aroma of the tobacco did not lessen its beastly pungency in the smallest degree.
>
> “I tilted the shade of my reading-lamp and looked all about. There was nothing unusual to be seen. Both windows were open and I went to one and thrust my head out, in order to learn if the odour came from outside. It did not. The air outside the window was fresh and clean. Then I remembered that when I had left my chambers in the afternoon, the smell had been stronger near the door than anywhere. I ran out to the door. In the passage I could smell nothing; but﻿—”
>
> He paused, glancing at his father.
>
> “Before I had stood there thirty seconds it was rising all about me like the fumes from a crater. By God, sir! I realised then that it was something﻿ ﻿… following me!”
>
> Dr. Cairn stood watching him, from the shadows beyond the big table, as he came forward and finished his whisky at a gulp.
>
> “That seemed to work a change in me,” he continued rapidly; “I recognised there was something behind this disgusting manifestation, something directing it; and I recognised, too, that the next move was up to me. I went back to my room. The odour was not so pronounced, but as I stood by the table, waiting, it increased, and increased, until it almost choked me. My nerves were playing tricks, but I kept a fast hold on myself. I set to work, very methodically, and fumigated the place. Within myself I knew that it could do no good, but I felt that I had to put up some kind of opposition. You understand, sir?”

**Cause:** D, detail left out: no descriptor of the passage mentions the chimes or the pipe.

### 15. draft-327 (drafted, interpretive)

**Question:** Why does Sime feel uneasy about the idea of Antony Ferrara being in the tomb?

**Rank of the source chunk:** bm25 1, dense 1, bm25+dense 1, descriptors -, dense+descriptors 9, all 4

**Question descriptors:** unease about someone's presence; discomfort with tomb visit; suspicion of hidden motives; fear of supernatural influence; anxiety over forbidden encounter

**Chunk descriptors:** exploring a tomb; unbreathable air; narrow passage; vertical shaft; possible snakes; fear of a man; duty to proceed; facing great peril

**Source chunk** (sax-rohmer_brood-of-the-witch-queen.epub, chunk 149, chapter XVIII: The Bats):

> “I don’t understand at all,” muttered Sime, “but as I presume you have a good reason for what you do, let it be as you propose. Can you give me any idea respecting what we may hope to find inside this place? I only entered once, and I am not anxious to repeat the experiment. The air is unbreathable, the descent to the level passage below is stiff work, and, apart from the inconvenience of navigating the latter passage, which as you probably know is only sixteen inches high, the climb up the vertical shaft into the tomb is not a particularly safe one. I exclude the possibility of snakes,” he added ironically.
>
> “You have also omitted the possibility of Antony Ferrara,” said Dr. Cairn.
>
> “Pardon my scepticism, doctor, but I cannot imagine any man voluntarily remaining in that awful place.”
>
> “Yet I am greatly mistaken if he is not there!”
>
> “Then he is trapped!” said Sime grimly, examining a Browning pistol which he carried. “Unless﻿—”
>
> He stopped, and an expression, almost of fear, crept over his stoical features.
>
> “That sixteen-inch passage,” he muttered﻿—“with Antony Ferrara at the further end!”
>
> “Exactly!” said Dr. Cairn. “But I consider it my duty to the world to proceed. I warn you that you are about to face the greatest peril, probably, which you will ever be called upon to encounter. I do not ask you to do this. I am quite prepared to go alone.”
>
> “That remark was wholly unnecessary, doctor,” said Sime rather truculently. “Suppose the other two proceed to their post.”

**Cause:** C, names lost: "Sime" and "Antony Ferrara" were lost; the unease and the tomb alone were not enough.

### 16. draft-341 (drafted, factual)

**Question:** What did Lake's men begin constructing?

**Rank of the source chunk:** bm25 2, dense 3, bm25+dense 1, descriptors -, dense+descriptors 9, all 1

**Question descriptors:** construction project initiation; group building activity; unspecified structure creation; commencing physical labor; collective effort underway

**Chunk descriptors:** surveying surrounding terrain; struggling under heavy gravity; observing distant lowlands and highlands; establishing a camp between regions; recognizing survival depends on location; sensing impending weather change; hurrying to move people to safety; organizing a disorganized group

**Source chunk** (tom-godwin_the-survivors.epub, chunk 17, chapter I):

> The workmen began the construction of shelters and he climbed up the side of the nearer hill. He reached its top, his breath coming fast in the gravity that was the equivalent of a burden half his own weight, and saw what the surrounding terrain was like.
>
> To the south, beyond the barren valley, the land could be seen dropping in its long sweep to the southern lowlands where the unicorns and swamp crawlers lived. To the north the hills climbed gently for miles, then ended under the steeply sloping face of an immense plateau. The plateau reached from western to eastern horizon, still white with the snows of winter and looming so high above the world below that the clouds brushed it and half obscured it.
>
> He went back down the hill as Lake’s men appeared. They started work on what would be a continuation of his own camp and he told Lake what he had seen from the hill.
>
> “We’re between the lowlands and the highlands,” he said. “This will be as near to a temperate altitude as Ragnarok has. We survive here﻿—or else. There’s no other place for us to go.”
>
> An overcast darkened the sky at noon and the wind died down to almost nothing. There was a feeling of waiting tension in the air and he went back to the Rejects, to speed their move into the woods. They were already going in scattered groups, accompanied by prowler guards, but there was no organization and it would be too long before the last of them were safely in the new camp.

**Cause:** C, names lost: "Lake" was lost; "construction project initiation" is general.

### 17. draft-342 (drafted, factual)

**Question:** What did Prentiss notice about Schroeder's hair?

**Rank of the source chunk:** bm25 1, dense 1, bm25+dense 1, descriptors -, dense+descriptors 3, all 1

**Question descriptors:** noticing someone's hair; observing physical appearance; attention to detail; curiosity about another person; visual observation

**Chunk descriptors:** past dishonors left behind; earning dishonor anew; fairness of new beginnings; disguised identity; forged identification; hard men with duty; night prowler attack; defending the wall

**Source chunk** (tom-godwin_the-survivors.epub, chunk 35, chapter I):

> “I see,” Schroeder said. The smile faded away and he looked into Lake’s eyes as he asked, “And what about our past dishonors, disgraces and such?”
>
> “They were left on the Constellation, too,” Lake said. “If anyone wants dishonor he’ll have to earn it all over again.”
>
> “That sounds fair,” Schroeder said. “That sounds as fair as anyone could ever ask for.”
>
> He turned away and Prentiss saw what he had noticed before: Schroeder’s black hair was coming out light brown at the roots. It was a color that would better match his light complexion and it was the color of hair that a man named Schrader, wanted by the police on Venus, had had.
>
> Hair could be dyed, identification cards could be forged﻿—but it was all something Prentiss did not care to pry into until and if Schroeder gave him reason to. Schroeder was a hard and dangerous man, despite his youth, and sometimes men of that type, when the chips were down, exhibited a higher sense of duty than the soft men who spoke piously of respect for Society﻿—and then were afraid to face danger to protect the society and the people they claimed to respect.
>
> A lone prowler came on the eleventh night following the wall’s completion. It came silently, in the dead of night, and it learned how to reach in and tear apart the leather lashings that held the pointed stakes in place and then jerk the stakes out of their sockets. It was seen as it was removing the third stake﻿—which would have made a large enough opening for it to come through﻿—and shot. It fell back and managed to escape into the woods, although staggering and bleeding.

**Cause:** D, detail left out: no descriptor of the passage mentions the hair.

### 18. draft-347 (drafted, interpretive)

**Question:** Why did Howard want to make the Gerns come?

**Rank of the source chunk:** bm25 2, dense 2, bm25+dense 1, descriptors -, dense+descriptors 4, all 1

**Question descriptors:** motivation behind summoning; desire for arrival; reasons for invitation; intent to bring; purpose of summoning

**Chunk descriptors:** meteor sighting; protecting younger children; leadership aspirations; community growth; post-winter activities; technological needs; communication strategy; using mockers for communication

**Source chunk** (tom-godwin_the-survivors.epub, chunk 120, chapter II):

> “Only a meteor,” West said. He looked at the line of older children who were standing protectingly in front of the younger ones, rocks in their hands with which to ward off the Gerns, and he smiled in the way he had when he was pleased with them.
>
> Howard watched the meteor trail fade swiftly into invisibility and felt his heartbeats slow from the first wild thrill to gray disappointment. Only a meteor.﻿ ﻿…
>
> But someday he might be leader and by then, surely, the Gerns would come. If not, he would find some way to make them come.
>
> Ten years later Howard Lake was leader. There were three hundred and fifty of them then and Big Spring was on its way to becoming Big Summer. The snow was gone from the southern end of the plateau and once again game migrated up the valleys east of the caves.
>
> There were many things to be done now that Big Winter was past and they could have the chance to do them. They needed a larger pottery kiln, a larger workshop with a wooden lathe, more diamonds to make cutting wheels, more quartz crystals to make binoculars and microscopes. They could again explore the field of inorganic chemistry, even though results in the past had produced nothing of value, and they could, within a few years, resume the metal prospecting up the plateau﻿—the most important project of all.
>
> Their weapons seemed to be as perfect as was possible but when the Gerns came they would need some quick and certain means of communication between the various units that would fight the Gerns. A leader who could not communicate with his forces and coordinate their actions would be helpless. And they had on Ragnarok a form of communication, if trained, that the Gerns could not detect or interfere with electronically: the mockers.

**Cause:** D, detail left out: no descriptor of the passage mentions the wish to make the Gerns come. The name "Gerns" was lost too, so it could also be group C.

### 19. draft-367 (drafted, factual)

**Question:** What did Collins advise Sanders to leave behind when he has fits of excitement?

**Rank of the source chunk:** bm25 1, dense 4, bm25+dense 2, descriptors 16, dense+descriptors 1, all 1

**Question descriptors:** advice on managing excitement; leaving something behind; fits of excitement; coping with strong emotions; guidance for emotional control

**Chunk descriptors:** discussion about pistols; fear of being attacked; confession of owning a revolver; apology for harsh words; warning about fits of excitement; suspicion of a past visit; accusation of leaving a card; citing facts without suggesting

**Source chunk** (walter-s-masterman_the-wrong-letter.epub, chunk 100, chapter XII: What Happened in the Night):

> “Sir James was very fond of pistols,” said the other, “he had one in London, too.”
>
> “Yes,” said Sanders, “he was always afraid of being attacked.”
>
> “I wonder you did not have one, too,” said Collins.
>
> “I did,” said Sanders and stopped.
>
> Collins was quite at his ease. Sander’s fit of wild jealousy was passing away. “Lost it?” he said.
>
> “Yes, I got rid of it,” said Sanders in some confusion.
>
> “But we must not stay here; if you tell me on your word of honour it was not you I heard, I will apologize for my words.”
>
> “Certainly I will, but it is to Miss Watson that an apology is due, not to me.”
>
> “Of course I cannot mention it to her, she would never forgive me. And I hope you will not do so.”
>
> Collins looked straight at him.
>
> “I should advise you to keep these fits of excitement within bounds﻿—and,” he added slowly, “when they do come on, to leave your revolver behind you.”
>
> “What do you mean?” said Sanders, turning white.
>
> “When you called on Sir James Watson and asked to see him, you were in one of those fits. It is dangerous.”
>
> “What do you mean?”
>
> “When you left your card under the door, with a note to say you must see him at once, I don’t suppose you forget the day,” and he looked at him with meaning.
>
> “Are you suggesting that I﻿—?”
>
> “I am suggesting nothing,” said Collins, sternly. “I am citing facts.”

**Cause:** C, names lost: "Collins" and "Sanders" were lost. The passage has "warning about fits of excitement", at rank 16.

### 20. draft-369 (drafted, factual)

**Question:** What did Collins notice when sunlight fell on the portrait of Sir James?

**Rank of the source chunk:** bm25 6, dense 1, bm25+dense 1, descriptors -, dense+descriptors 17, all 3

**Question descriptors:** sunlight on portrait; noticing details in painting; observing visual change; effect of light on image; reaction to illuminated artwork

**Chunk descriptors:** investigating a disappearance; deductive reasoning about guilt; searching for clues; family resemblance revealed; unexpected discovery; hidden identity; portrait as evidence; mystery and suspicion

**Source chunk** (walter-s-masterman_the-wrong-letter.epub, chunk 132, chapter XV: The Crisis):

> Collins continued.
>
> “The first thing which put me on the track was the fact that no news had been heard of Lewis. I was certain that he had nothing to do with the crime, and yet he had disappeared. His confusion when asked to go to Leveson Square was taken to be a sign of guilt, but if there was no guilt there must be another explanation. He had not fled instantly. He had gone back to his lodgings, and paid his bill, and then gone. There was, therefore, I argued, another reason for going. It must be connected in some way with Sir James, especially when he had said that he was going there on that afternoon. There was a hue and cry out for him, and he had not come forward to clear himself. Then he must have a reason beyond the mere shrinking from publicity.
>
> “Then it is difficult for a man without friends, as he appeared to be, to disappear entirely, as he seemed to have done.
>
> “If it was anything to do with Sir James, there might conceivably be a clue at this house. On the first night I was here as the sun was setting a ray shone on that portrait of Sir James, and I saw Lewis looking at me.”
>
> “What do you mean?” said Mabel, startled.
>
> “I mean the likeness was unmistakable. The light was peculiar, and the eyes, nose and forehead were all that showed up, and there was the striking family likeness.”

**Cause:** D, detail left out: no descriptor of the passage mentions the sunlight.
