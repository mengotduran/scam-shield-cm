"""Messages for the "Real or fake?" challenge.

Every message here is made up: the names, phone numbers (600 00 00 xx),
amounts, dates and transaction ids are invented. The real ones copy the format
of genuine MTN MoMo and Orange Money messages; the fake ones copy the tricks
seen in reported scams. None of them is a row from data/.

ScamShield is not expected to get all of them right: the last fake is a kind
of scam the rules don't know yet, and the challenge shows that honestly.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    text: str
    is_scam: bool
    explain_en: str  # why it's real or fake, shown after the guess
    explain_fr: str


CARDS: tuple[Card, ...] = (
    # --- Real formats ------------------------------------------------------
    Card(
        "You have received 15000 XAF from MARIE NGONO (237600000011) on your mobile money account at "
        "2026-12-12 18:24:07. Message from sender: school fees. Your new balance:16250 XAF. "
        "Financial Transaction Id: 10293847561.",
        False,
        "Real MTN format: exact time down to the second, the sender's message is just their note, "
        "and the new balance comes after it.",
        "Vrai format MTN : heure exacte à la seconde, le message de l'expéditeur n'est que sa note, "
        "et le nouveau solde vient après.",
    ),
    Card(
        "Transfert de 5000 FCFA effectue avec succes a PAUL ATANGANA (237600000012) le 2026-12-13 09:41:22. "
        "FRAIS 50 FCFA. transaction Id: 10293847562. Reference: 10293847563. Nouveau solde est: 12430 FCFA.",
        False,
        "Real MTN format for money you sent: exact time, fees, transaction id and your new balance.",
        "Vrai format MTN pour un transfert envoyé : heure exacte, frais, identifiant et nouveau solde.",
    ),
    Card(
        "Your payment of 500 XAF to MTNC BUNDLES_FORFAITS has been completed at 2026-12-14 07:12:45. "
        "Your new balance: 2310 XAF. Fee was 0 XAF. Message: -. Transaction Id: 10293847564. "
        "237,000 SUPER PRIZES to win by making your MoMo transactions starting from 5237F. "
        "Try your luck on *126# or on bit.ly/MyMoMo1. Info: 8787 or 650528787",
        False,
        "Real, even with the prizes and the link. MTN invites you to TRY your luck through *126#, "
        "it never says you HAVE won. The number 650528787 is MTN's official line.",
        "Vrai, malgré les prix et le lien. MTN vous invite à TENTER votre chance via *126#, "
        "il ne dit jamais que vous AVEZ gagné. Le 650528787 est la ligne officielle de MTN.",
    ),
    Card(
        "Vous avez effectue avec succes le retrait de 10000 FCFA de votre compte mobile money chez "
        "ETS KAMGA le 2026-12-11 16:05:39. Votre nouveau solde est de:3120 FCFA. Transaction Id: 10293847565",
        False,
        "Real MTN format for a cash withdrawal at an agent.",
        "Vrai format MTN pour un retrait chez un agent.",
    ),
    Card(
        "Current balance: 4520 FCFA ; Available balance: 4520 FCFA ; Airtime  balance: 0 FCFA ; "
        "MTN MoMo Gift Balance: 0.",
        False,
        "Real MTN balance message, sent after you check your balance on *126#.",
        "Vrai message de solde MTN, envoyé quand vous consultez votre solde sur *126#.",
    ),
    Card(
        "Depot effectue par 237600000021 DUALWALLETOM to 237600000022 JEAN MBALLA. Informations detaillees: "
        "Montant de transaction : 2000 FCFA, ID transaction : 1029384756, Frais : 0 FCFA, Commission : 0 FCFA, "
        "Montant Net du Credit : 2000 FCFA, Nouveau Solde : 2350.00 FCFA.",
        False,
        "Real Orange Money format for a deposit. It has numbers in it, but it never asks you to do anything.",
        "Vrai format Orange Money pour un dépôt. Il contient des numéros, mais ne vous demande rien.",
    ),
    # --- Fakes ---------------------------------------------------------------
    Card(
        "MobileMoney\nYou have received 75000 XAF from ALAIN FOTSO (600000031) on your mobile money account "
        "at 2026-12-14 Message from sender: Your new balance: 78,500 XAF. Financial Transaction Id: 10293847566.",
        True,
        "Fake receipt. The 'new balance' is typed inside the sender's message, there is no exact time, "
        "and the scammer typed 'MobileMoney' at the top to look official. Dial *126# to see your real balance.",
        "Faux reçu. Le « nouveau solde » est écrit dans le message de l'expéditeur, il n'y a pas d'heure "
        "exacte, et l'escroc a tapé « MobileMoney » en haut pour faire officiel. Composez *126# pour voir "
        "votre vrai solde.",
    ),
    Card(
        "Bonjour, je vous ai envoyé 75000 F par erreur, c'était pour l'hôpital de ma mère. "
        "SVP renvoyez au 600 00 00 31, Dieu vous bénisse.",
        True,
        "The follow-up to a fake receipt: no money arrived, but they ask you to send it 'back'.",
        "La suite d'un faux reçu : aucun argent n'est arrivé, mais on vous demande de le « renvoyer ».",
    ),
    Card(
        "FELICITATIONS! Votre numéro a été tiré au sort. Vous avez gagné 500 000 FCFA à la promo MoMo. "
        "Appelez le service client au 600 00 00 32 pour recevoir votre prime.",
        True,
        "Says you have already won, and asks you to call a personal number. Real promos never do either.",
        "Dit que vous avez déjà gagné et vous demande d'appeler un numéro personnel. Les vraies promos ne "
        "font jamais ni l'un ni l'autre.",
    ),
    Card(
        "Orange Money: votre compte sera bloqué dans 24h. Pour le réactiver, envoyez le code que vous allez "
        "recevoir par SMS à notre agent au 600000033.",
        True,
        "Asks for the code sent to your phone. With it they can take over your account. Never share a code.",
        "Demande le code envoyé sur votre téléphone. Avec lui, ils prennent votre compte. Ne partagez "
        "jamais un code.",
    ),
    Card(
        "MTN MoMo: Your account will be suspended today. Verify your details here to keep your money: "
        "http://mtn-momo-verify.com/cm",
        True,
        "The link is not an MTN website (mtn.cm). It's a copy made to steal your details.",
        "Le lien n'est pas un site MTN (mtn.cm). C'est une copie faite pour voler vos informations.",
    ),
    Card(
        "Hello na me your cousin, I don change number. I dey for hospital, abeg send me 20000 for this "
        "new number 600 00 00 34, I go pay you back tomorrow.",
        True,
        "Fake: a 'relative' with a new number who needs money urgently. ScamShield doesn't know this "
        "trick yet, so it can miss it. Call the person on their old number before sending anything.",
        "Faux : un « proche » avec un nouveau numéro qui a besoin d'argent en urgence. ScamShield ne "
        "connaît pas encore cette arnaque et peut la manquer. Appelez la personne sur son ancien numéro "
        "avant d'envoyer quoi que ce soit.",
    ),
)
