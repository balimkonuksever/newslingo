import type { WrittenNews } from "../../written-articles";

/*
 * Adapted by Claude (Opus 5.6) on 2026-12-31 from the Department for
 * Environment, Food and Rural Affairs' GOV.UK story of 30 December 2026,
 * under the Open Government Licence v3.0.
 */
export const A_NEW_NATIONAL_FOREST: WrittenNews = {
  slug: "a-new-national-forest-for-north-east-england",
  kind: "NEWS",
  title: "A New National Forest for North-East England",
  shortSummary:
    "The UK government plans a large new forest near Newcastle and other cities, so that more people can enjoy nature close to home.",
  categorySlug: "world",
  difficulty: "B1",
  source: {
    name: "Department for Environment, Food & Rural Affairs",
    url: "https://www.gov.uk/government/news/government-confirms-75m-for-new-national-forest-in-north-east",
    publishedAt: new Date("2026-12-30T00:01:02Z"),
    licence: "OGL_3_0",
  },
  publishedOnSite: new Date("2026-12-31"),
  paragraphs: [
    {
      english:
        "The north-east of England will get a new national forest. The UK government described its plans on 30 December and promised up to £7.5 million for the project. It says the forest will make it easier for people in Newcastle, Durham, Gateshead, Sunderland and other places to spend time in nature.",
      turkish:
        "İngiltere'nin kuzeydoğusu yeni bir ulusal ormana kavuşacak. Birleşik Krallık hükümeti planlarını 30 Aralık'ta açıkladı ve proje için 7,5 milyon sterline kadar kaynak sözü verdi. Hükümete göre orman sayesinde Newcastle, Durham, Gateshead, Sunderland ve başka yerlerde yaşayanlar doğada daha kolay vakit geçirebilecek.",
    },
    {
      english:
        "When it is finished, the forest is expected to cover up to 600 square miles, or about 1,550 square kilometres. The plan is not only about new trees. Kim McGuinness, the mayor of the region, says that existing woods will be made bigger, connected to each other and opened to the public. In the countryside, farmers will be encouraged to plant trees on their land. The government says they can do this and still produce food.",
      turkish:
        "Tamamlandığında ormanın 600 mil kareye, yani yaklaşık 1.550 kilometrekareye varan bir alanı kaplaması bekleniyor. Plan yalnızca yeni ağaçlardan ibaret değil. Bölgenin belediye başkanı Kim McGuinness, mevcut koruların genişletileceğini, birbirine bağlanacağını ve halka açılacağını söylüyor. Kırsal kesimde de çiftçiler arazilerine ağaç dikmeye teşvik edilecek. Hükümet, çiftçilerin bunu yaparken gıda üretmeyi de sürdürebileceğini belirtiyor.",
    },
    {
      english:
        "The forest could help many people. About 1.8 million people live in the area. According to the government, 70% of them have homes in neighbourhoods with fewer trees than average. It expects the forest to be especially useful for communities that do not have good green spaces and are among the poorest in the country.",
      turkish:
        "Orman pek çok kişiye yarar sağlayabilir. Bölgede yaklaşık 1,8 milyon kişi yaşıyor. Hükümete göre bunların yüzde 70'inin evi, ortalamadan daha az ağaç bulunan mahallelerde. Hükümet, ormanın özellikle nitelikli yeşil alanlardan yoksun olan ve ülkenin en yoksul kesimleri arasında yer alan topluluklara faydalı olmasını bekliyor.",
    },
    {
      english:
        "McGuinness believes that a simple walk in the woods makes people happier and healthier. In her opinion, having nature nearby will be good for mental health and make people want to exercise more. Another local leader says that trees also help wildlife and make the air cleaner.",
      turkish:
        "McGuinness, ormanda yapılan basit bir yürüyüşün insanları daha mutlu ve daha sağlıklı kıldığına inanıyor. Ona göre doğanın yakında olması ruh sağlığına iyi gelecek ve insanlarda daha çok egzersiz yapma isteği uyandıracak. Bölgedeki başka bir yönetici de ağaçların yaban hayatına da yararlı olduğunu ve havayı temizlediğini söylüyor.",
    },
    {
      english:
        "This will be England's third new national forest. The first, the Western Forest, was launched in March 2025. In its first year, trees were planted on 242 hectares, more than expected. The second is the Forest of Marston Vale, where the first tree was planted in November 2026.",
      turkish:
        "Bu, İngiltere'nin üçüncü yeni ulusal ormanı olacak. Bunların ilki olan Western Forest projesi Mart 2025'te başladı. İlk yılında 242 hektarlık alana ağaç dikildi; bu, beklenenden fazlaydı. İkincisi ise ilk ağacı Kasım 2026'da dikilen Marston Vale Ormanı.",
    },
    {
      english:
        "Newcastle City Council will lead the new project and work with other councils and with two forest organisations in the region. The official launch is planned for May 2027, but the plan is to plant the first tree in November, when the next planting season starts. The Forestry Commission says that millions of new trees will be planted. However, the announcement does not say when the forest will be ready.",
      turkish:
        "Yeni projeyi, diğer yerel yönetimlerle ve bölgedeki iki orman kuruluşuyla birlikte çalışacak olan Newcastle Belediyesi yürütecek. Resmî açılışın Mayıs 2027'de yapılması planlanıyor, ancak ilk ağacın bir sonraki dikim mevsiminin başlayacağı kasım ayında dikilmesi öngörülüyor. Ormancılık Komisyonu milyonlarca yeni ağaç dikileceğini söylüyor. Açıklamada ise ormanın ne zaman hazır olacağı belirtilmiyor.",
    },
  ],
  senseChoices: {
    2: {
      about: ["about-approximately", "about-topic"],
      that: ["that-conjunction"],
      public: ["public-noun"],
      plant: ["plant-verb"],
    },
    3: {
      about: ["about-approximately"],
      live: ["live-reside"],
      help: ["help-verb"],
      that: ["that-relative"],
      spaces: ["space-area"],
      country: ["country-nation"],
    },
    4: {
      that: ["that-conjunction", "that-conjunction"],
      walk: ["walk-trip"],
      help: ["help-verb"],
    },
    5: {
      launched: ["launch-begin"],
      second: ["second-ordinal"],
    },
    6: {
      work: ["work-job"],
      plant: ["plant-verb"],
      may: ["may-month"],
      next: ["next-following"],
      that: ["that-conjunction"],
    },
  },
  keyVocabulary: [
    { paragraph: 2, word: "existing" },
    { paragraph: 2, word: "connected" },
    { paragraph: 2, word: "encouraged" },
    { paragraph: 3, word: "neighbourhoods" },
    { paragraph: 4, word: "wildlife" },
    { paragraph: 5, word: "launched" },
    { paragraph: 6, word: "season" },
    { paragraph: 6, word: "announcement" },
  ],
  expressions: [],
};
