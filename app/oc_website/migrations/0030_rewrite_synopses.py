"""Replace the borrowed synopses with our own, written in one voice."""

from django.db import migrations

SYNOPSES = {
    "an1": (
        "<p>Twelve-year-old Kozue Ayuhara transfers to Fujimi and tries out "
        "for the volleyball team. Coach Hongō sees her talent at once, and "
        "her friendship with teammate Midori Hayakawa carries her through "
        "the hard days. But the higher Kozue climbs, from the school team "
        "towards the national side and the world stage, the heavier the "
        "pressure, the rivalries and the heartbreak get.</p>"
        "<p>Based on Chikako Urano's manga, and one of the very first sports "
        "anime made for girls.</p>"
    ),
    "an1m": (
        "<p>The four Attack No. 1 films, which retell the TV series' story "
        "of Kozue Ayuhara and the Fujimi volleyball team in a few "
        "hours.</p>"
    ),
    "ashita_e_attack": (
        "<p>A handful of girls who love volleyball start a club at their "
        "high school. They begin as a weak, disorganised team, but stubborn "
        "passion and hard work turn them into one of the best sides around, "
        "and now they're going for the national high school championship. "
        "It hurts, it's hard, and the friends they make along the way are "
        "what keeps them going.</p>"
    ),
    "corrector_yui": (
        "<p>In the near future, every computer in the world runs on one "
        "network, ComNet. Yui Kasuga is a schoolgirl who can barely switch a "
        "computer on, so she's the last person you'd expect IR, a "
        "raccoon-like Corrector program, to ask to save it. The rogue AI "
        "Grosser, built to manage ComNet, wants to rule it instead. To stop "
        "him, Yui has to win over the seven other runaway Correctors and "
        "find ComNet's creator, Professor Inukai.</p>"
    ),
    "corrector_yui_2": (
        "<p>Back in ComNet, Yui and the Correctors face a new virus that "
        "tears through the network, and Ai, a Corrector who works alone and "
        "seems to have plans of her own. At the centre of it all is a lost "
        "little girl who might be tied to the virus.</p>"
    ),
    "cuore": (
        "<p>Enrico Bottini is a kind boy with a strong sense of justice, "
        "growing up in Turin. A new school year takes away his beloved "
        "teacher, Miss Delcati, and brings the stern Mr. Perboni in her "
        "place. Over the year Enrico's class learns to respect him, and "
        "learns a lot about love, life and kindness along the way.</p>"
        "<p>Based on Edmondo De Amicis' novel <i>Cuore</i>.</p>"
    ),
    "fables": (
        "<p>Rocky the young woodchuck leaves home to dig a burrow of his own "
        "in the Green Forest. There he meets Polly, timid Peter Rabbit, "
        "gossipy Sammy Jay, prankster Chatterer the Red Squirrel, wise "
        "Grandfather Frog and many more, all trying to live together in "
        "peace while keeping clear of Reddy Fox, hawks and people.</p>"
        "<p>Based on Thornton W. Burgess's animal stories from the 1910s, "
        "it shares his love of nature: careful animal behaviour, a strong "
        "sense of community, lovely colours and a gentle score.</p>"
    ),
    "gensei_shugoshin": (
        "<p>The Pi-hyoro family are guardian deities who exorcise demons "
        "for a living, and it's not an easy living: the demons are strong "
        "and the clients pay late. On top of that, they might not even "
        "belong in this timeline.</p>"
    ),
    "glass_mask": (
        "<p>Maya Kitajima isn't the prettiest girl or the cleverest, but "
        "give her a role and she becomes someone else. Her mother forbids "
        "her to act, so Maya runs away to study under Chigusa Tsukikage, a "
        "once-great actress whose face was scarred on stage. What follows "
        "is the long, obsessive road to the stage.</p>"
        "<p>Based on Suzue Miuchi's manga.</p>"
    ),
    "ichigatsu": (
        "<p>A portrait of a young woman carrying an old hurt, and the crush "
        "she develops on the man who lives next door.</p>"
    ),
    "jeanie": (
        "<p>Virginia, during the American Civil War. Jeanie has been "
        "waiting for Robert ever since they promised as children to marry. "
        "Then the war comes, and Robert returns wearing a Northern uniform. "
        "Only when the fighting ends, and many misadventures later, can "
        "they keep their promise.</p>"
    ),
    "kyoufu_shinbun": (
        "<p>Every morning, for no reason he knows, Rei finds the Horror "
        "News waiting for him: a newspaper that reports deaths and "
        "disasters before they happen.</p>"
        "<p>Based on Jirō Tsunoda's classic horror manga.</p>"
    ),
    "lassie": (
        "<p>John is a cheerful boy in a small English coal-mining town. One "
        "day he finds a lost puppy among a flock of sheep and takes her "
        "home: Lassie, clever and loving, soon the whole town's favourite "
        "and more a sister to John than a pet. When the mine runs out of "
        "coal, John asks its owner to keep looking, and the price is "
        "Lassie, who is taken away to Scotland. Unhappy there, she is set "
        "free by the owner's granddaughter Priscilla, and begins the long "
        "journey home.</p>"
        "<p>Based on Eric Knight's <i>Lassie Come-Home</i>.</p>"
    ),
    "mhsro": (
        "<p>In Hakum Village, chosen children become Riders: instead of "
        "hunting monsters, they hatch them from eggs, raise them and ride "
        "them. Riding is taboo in a world of hunters, so the village keeps "
        "to itself. When the Blight returns and turns the forest's monsters "
        "violent, Lute and his friends Cheval, Lilia and Navirou have to "
        "find a way to stop it without destroying the monsters it "
        "infects.</p>"
        "<p>Our release covers episodes 49 to 75.</p>"
    ),
    "noroi_no_one_piece": (
        "<p>Yūko, Kaori and Michiyo are thrilled when a mysterious package "
        "brings them a beautiful flowered dress, the perfect thing to wear "
        "in front of the boys they like. The gift turns out to be far less "
        "lucky than it looks.</p>"
    ),
    "paris_no_isabelle": (
        "<p>Paris, 1870. As the city falls under siege and Napoleon III's "
        "army is defeated, fifteen-year-old Isabelle Rostain escapes to "
        "London disguised as a boy, and becomes a secret agent.</p>"
    ),
    "radio_city_fantasy": (
        "<p>Spring. In an underpass by the west exit of Shinjuku Station, "
        "Hiroshi meets a girl named Yūko. Guided by his notebook of "
        "street-corner tales, the two slip into a spring that isn't quite "
        "real and fly off in a biplane towards fairyland, while in the real "
        "world summer turns to autumn.</p>"
    ),
    "saint_tail": (
        "<p>By day, Meimi Haneoka is an ordinary schoolgirl. By night, "
        "she's Saint Tail, the thief who steals back what was taken "
        "dishonestly. Her friend Seira Mimori, a nun in training, hears the "
        "troubles of the people who come to the church to pray. Daiki "
        "Asuka Jr., a detective's son, is hot on Saint Tail's trail, and "
        "she plays fair, sending him notice of every caper before it "
        "happens.</p>"
    ),
    "sequence": (
        "<p>Toshiaki lost his memory in an accident when he was six. Now a "
        "girl visits him from his own future, bringing new hope and a new "
        "mystery.</p>"
    ),
    "umi_no_yami": (
        "<p>Twin sisters Ruka and Rumi Kobayakawa are in love with the same "
        "boy, the athletic upperclassman Katsuyuki Tōma. Rumi seems happy "
        "for Ruka when she starts going out with him, until a strange "
        "bacterium infects the twins, gives them terrifying psychic powers "
        "and changes Rumi completely. Now she will let nothing and no one "
        "stand between her and Katsuyuki, not even her sister.</p>"
    ),
    "wandering_girl_nell": (
        "<p>Nell lives in London with her grandfather, Mr Trent, who runs a "
        "shop there. When he can't pay back a loan, the two have to run, "
        "and they set off across Britain in search of Nell's mother.</p>"
        "<p>Based on Charles Dickens' <i>The Old Curiosity Shop</i>.</p>"
    ),
    "wandering_sun": (
        "<p>Two baby girls are born in the same hospital, one to a wealthy "
        "family and one to a hard household in the slums. Out of a personal "
        "grudge, the nurse Michiko secretly swaps them. Years later their "
        "lives keep crossing: rich Miki torments poor Nozomi, yet both "
        "dream of becoming singers.</p>"
    ),
}


def rewrite(apps, schema_editor):
    Project = apps.get_model("oc_website", "Project")
    for slug, synopsis in SYNOPSES.items():
        Project.objects.filter(slug=slug).update(synopsis=synopsis)


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0029_release_sizes_and_media_info")]
    operations = [migrations.RunPython(rewrite, migrations.RunPython.noop)]
