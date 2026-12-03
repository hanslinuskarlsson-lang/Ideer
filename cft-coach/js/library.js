// Övningsbibliotek och reflektionsfrågor.
// Allt innehåll är kuraterat här – AI (v0.2) ska bara välja ur detta, aldrig hitta på fritt.

export const CATEGORIES = {
  soothe: 'Lugnande',
  self: 'Medkännande jaget',
  critic: 'Den inre kritikern',
  drive: 'Driv i balans',
  body: 'Kropp och närvaro',
};

export const SYSTEMS = {
  hot: { label: 'Hot', hint: 'oro, stress, ilska, skam' },
  driv: { label: 'Driv', hint: 'jaga, prestera, måsten' },
  lugn: { label: 'Lugn', hint: 'trygghet, vila, närhet' },
};

// type 'breath': andningscirkel. type 'guided': steg med ungefärlig tid (sekunder).
export const EXERCISES = [
  // --- Lugnande ---
  {
    id: 'andningsrytm',
    title: 'Lugnande andningsrytm',
    category: 'soothe',
    type: 'breath',
    inhale: 4, exhale: 6, duration: 60,
    intro: 'Låt andningen bli lite långsammare och utandningen lite längre än inandningen. Inget behöver bli perfekt.',
  },
  {
    id: 'hand-pa-hjartat',
    title: 'Hand på hjärtat',
    category: 'soothe',
    type: 'breath',
    inhale: 4, exhale: 6, duration: 60,
    intro: 'Lägg en hand på bröstet eller magen. Känn värmen och trycket från handen medan du andas långsamt.',
  },
  {
    id: 'langsam-rytm',
    title: 'Långsam rytm',
    category: 'soothe',
    type: 'breath',
    inhale: 5, exhale: 5, duration: 90,
    intro: 'Ungefär sex andetag i minuten – en rytm som hjälper kroppen att varva ner. Andas genom näsan om det går.',
  },
  {
    id: 'vila-i-botten',
    title: 'Vila i botten',
    category: 'soothe',
    type: 'breath',
    inhale: 4, exhale: 6, holdOut: 2, duration: 72,
    intro: 'Andas ut långsamt och låt det bli en kort, naturlig paus innan nästa inandning. Ingen ansträngning – bara vila.',
  },
  {
    id: 'andas-in-lugn',
    title: 'Andas in lugn, andas ut vänlighet',
    category: 'self',
    type: 'breath',
    inhale: 4, exhale: 6, duration: 75,
    inLabel: 'Lugn in', outLabel: 'Vänlighet ut',
    intro: 'Tänk ordet ”lugn” på inandningen och ”vänlighet” på utandningen, riktat mot dig själv.',
  },
  {
    id: 'trygg-plats',
    title: 'En trygg plats',
    category: 'soothe',
    type: 'guided',
    steps: [
      ['Blunda eller sänk blicken. Ta två lugna andetag.', 15],
      ['Föreställ dig en plats där du känner dig trygg – verklig eller påhittad.', 20],
      ['Vad ser du? Vad hör du? Hur känns luften?', 25],
      ['Tänk dig att platsen är glad att du är där. Den finns här för dig.', 20],
    ],
  },
  {
    id: 'vanligt-ansikte',
    title: 'Vänligt ansikte, vänlig röst',
    category: 'soothe',
    type: 'guided',
    steps: [
      ['Slappna av i pannan och käken. Låt ett litet, mjukt leende komma.', 15],
      ['Andas långsamt några andetag med det vänliga uttrycket kvar.', 20],
      ['Säg tyst till dig själv, med varm ton: ”Hej. Jag är här.”', 15],
      ['Lägg märke till om något i kroppen ändras, även lite.', 15],
    ],
  },
  // --- Medkännande jaget ---
  {
    id: 'medkannande-jaget',
    title: 'Ditt medkännande jag',
    category: 'self',
    type: 'guided',
    steps: [
      ['Andas lugnt några andetag. Sitt stadigt.', 15],
      ['Föreställ dig den version av dig som är klok, stark och varm.', 20],
      ['Hur står du? Hur låter din röst? Vilket ansiktsuttryck har du?', 25],
      ['Den här versionen vill dig väl och tar inte illa vid sig av det svåra. Stanna i det en stund.', 25],
    ],
  },
  {
    id: 'medkannande-gestalt',
    title: 'En medkännande gestalt',
    category: 'self',
    type: 'guided',
    steps: [
      ['Föreställ dig en gestalt som är helt på din sida – en person, ett djur, ett ljus, vad som helst.', 20],
      ['Den förstår hur svårt livet kan vara och dömer dig inte.', 20],
      ['Vad skulle den säga till dig just idag?', 25],
      ['Låt orden landa. Du behöver inte tro på dem helt.', 15],
    ],
  },
  {
    id: 'som-till-en-van',
    title: 'Som till en vän',
    category: 'self',
    type: 'guided',
    steps: [
      ['Tänk på något som är svårt för dig just nu.', 15],
      ['Tänk dig att en nära vän var i samma situation.', 15],
      ['Vad skulle du säga till hen? Med vilken ton?', 25],
      ['Prova att säga samma sak till dig själv.', 20],
    ],
  },
  {
    id: 'medkansla-fras',
    title: 'Tre meningar',
    category: 'self',
    type: 'guided',
    steps: [
      ['Säg tyst: ”Det här är svårt just nu.”', 15],
      ['”Andra människor känner också så här ibland.”', 15],
      ['”Får jag vara vänlig mot mig själv i det här.”', 15],
      ['Andas lugnt och upprepa den mening som kändes viktigast.', 20],
    ],
  },
  // --- Inre kritikern ---
  {
    id: 'lyssna-pa-kritikern',
    title: 'Lyssna på kritikern',
    category: 'critic',
    type: 'guided',
    steps: [
      ['Vad har din inre kritiker sagt till dig senaste dygnet?', 20],
      ['Lägg märke till tonen. Låter den hjälpsam, eller arg och föraktfull?', 20],
      ['Hur känns det i kroppen när den pratar?', 20],
      ['Du behöver inte göra något åt det. Bara se den för vad den är: en röst, inte sanningen.', 15],
    ],
  },
  {
    id: 'kritikerns-radsla',
    title: 'Vad är kritikern rädd för?',
    category: 'critic',
    type: 'guided',
    steps: [
      ['Tänk på något din kritiker brukar säga.', 15],
      ['Fråga: vad försöker den skydda mig från? Vad är den rädd ska hända?', 25],
      ['Ofta är kritikern en orolig del som lärt sig att hårdhet skyddar.', 15],
      ['Kan du möta den rädslan med lite värme i stället för hårdhet?', 20],
    ],
  },
  {
    id: 'byt-rost',
    title: 'Byt röst',
    category: 'critic',
    type: 'guided',
    steps: [
      ['Välj en sak du kritiserat dig själv för nyligen.', 15],
      ['Formulera den medkännande versionen: vad skulle hjälpa dig att göra bättre nästa gång, och samtidigt vara snällt?', 30],
      ['Säg den tyst, med en varm och stadig röst.', 15],
      ['Jämför: vilken röst skulle du vilja ha som tränare?', 15],
    ],
  },
  // --- Driv i balans ---
  {
    id: 'tre-sma-saker',
    title: 'Tre små saker',
    category: 'drive',
    type: 'guided',
    steps: [
      ['Tänk på en liten sak som var bra idag eller igår.', 20],
      ['En till – gärna något någon annan gjorde.', 20],
      ['En tredje – något du själv gjorde, hur litet som helst.', 20],
      ['Stanna en stund i känslan, utan att skynda vidare.', 15],
    ],
  },
  {
    id: 'tillrackligt-bra',
    title: 'Tillräckligt bra idag',
    category: 'drive',
    type: 'guided',
    steps: [
      ['Vad känns som ett måste just nu?', 15],
      ['Vad vore tillräckligt bra idag – inte perfekt?', 25],
      ['Vad kan du släppa eller skjuta på, utan att något farligt händer?', 20],
      ['Andas ut långsamt och ge dig själv tillåtelse till lagom.', 15],
    ],
  },
  {
    id: 'pausa-drivet',
    title: 'Pausa jakten',
    category: 'drive',
    type: 'guided',
    steps: [
      ['Lägg märke till hur kroppen känns när du är i ”måste”-läge. Var sitter det?', 20],
      ['Sänk axlarna. Ta tre långsamma utandningar.', 20],
      ['Fråga: vad jagar jag just nu, och vad behöver jag egentligen?', 25],
    ],
  },
  // --- Kropp och närvaro ---
  {
    id: 'kanslans-plats',
    title: 'Känslans plats',
    category: 'body',
    type: 'guided',
    steps: [
      ['Vilken känsla finns här just nu? Sätt ett ord på den.', 15],
      ['Var i kroppen känns den mest?', 20],
      ['Andas mjukt runt det stället, som om du gav det mer utrymme.', 25],
      ['Känslor kommer och går. Den här får vara här en stund.', 15],
    ],
  },
  {
    id: 'kort-kroppsskanning',
    title: 'Kort kroppsskanning',
    category: 'body',
    type: 'guided',
    steps: [
      ['Känn fötterna mot golvet.', 15],
      ['Känn tyngden i sätet och ryggen.', 15],
      ['Lägg märke till axlar, käke och panna. Släpp lite om det går.', 20],
      ['Känn hela kroppen andas. Du är här.', 15],
    ],
  },
  {
    id: 'grundning-321',
    title: 'Grundning 3-2-1',
    category: 'body',
    type: 'guided',
    steps: [
      ['Lägg märke till tre saker du ser.', 20],
      ['Två saker du hör.', 15],
      ['En sak du känner med kroppen – kläderna, stolen, luften.', 15],
      ['Ta ett långsamt andetag.', 10],
    ],
  },
  {
    id: 'ge-och-ta-emot',
    title: 'Ge och ta emot',
    category: 'self',
    type: 'guided',
    steps: [
      ['Andas långsamt.', 10],
      ['På inandningen: tänk ”värme till mig”.', 25],
      ['På utandningen: tänk ”värme till någon annan” – någon du tycker om, eller någon som har det svårt.', 25],
      ['Låt det flöda åt båda håll några andetag till.', 15],
    ],
  },
];

// Reflektionsfrågor. `for` = vilka kategorier frågan passar efter.
export const QUESTIONS = [
  { id: 'q-van', text: 'Vad hade en god vän sagt till dig om det som tynger idag?', for: ['self', 'critic', 'soothe'] },
  { id: 'q-behov', text: 'Vad behöver du mest just nu – inte vad du borde?', for: ['soothe', 'drive', 'body'] },
  { id: 'q-kritiker', text: 'Vad har din inre kritiker sagt idag? Vad vill den egentligen skydda?', for: ['critic'] },
  { id: 'q-snall-handling', text: 'Vilken liten snäll sak kan du göra för dig själv idag?', for: ['soothe', 'self', 'drive'] },
  { id: 'q-lagom', text: 'Vad är tillräckligt bra idag?', for: ['drive'] },
  { id: 'q-uppskattning', text: 'Vad uppskattade du, hos dig själv eller någon annan, senast?', for: ['drive', 'self'] },
  { id: 'q-kropp', text: 'Vad säger kroppen just nu, om du lyssnar?', for: ['body', 'soothe'] },
  { id: 'q-svar', text: 'Vad är svårt just nu, med en mening?', for: ['self', 'body', 'critic'] },
  { id: 'q-trygghet', text: 'När kände du dig senast lite trygg eller lugn? Vad bidrog?', for: ['soothe'] },
  { id: 'q-medkansla-modig', text: 'Finns det något svårt du skulle kunna möta med lite mod och värme idag?', for: ['self', 'critic'] },
  { id: 'q-vila', text: 'Var i dagen finns det plats för en kort paus?', for: ['drive', 'body'] },
  { id: 'q-ton', text: 'Om du pratade med dig själv som en snäll tränare – vad skulle du säga nu?', for: ['critic', 'self'] },
];

// Fristående andning från startsidan (räknas inte som check-in).
export const BREATH_PATTERNS = [
  { id: 'lugnande', title: 'Lugnande', inhale: 4, exhale: 6, hint: 'längre utandning' },
  { id: 'langsam', title: 'Långsam', inhale: 5, exhale: 5, hint: 'sex andetag/min' },
  { id: 'vila', title: 'Vila i botten', inhale: 4, exhale: 6, holdOut: 2, hint: 'kort paus efter utandningen' },
  { id: 'djup', title: 'Djup vila', inhale: 4, exhale: 8, hint: 'mycket lång utandning' },
  { id: 'fyrkant', title: 'Fyrkant', inhale: 4, holdIn: 4, exhale: 4, holdOut: 4, hint: 'hoppa över hållen om det känns obekvämt' },
];

export const FEELING_WORDS = {
  hot: ['orolig', 'stressad', 'arg', 'skamsen', 'rädd', 'irriterad'],
  driv: ['jagad', 'ivrig', 'splittrad', 'pressad', 'taggad', 'rastlös'],
  lugn: ['lugn', 'trygg', 'trött', 'nöjd', 'varm', 'stilla'],
};
