import type { WrittenNews } from "../../written-articles";

/*
 * Adapted by Claude (Opus 5.6) on 2026-12-30 from the Department for Energy
 * Security and Net Zero's GOV.UK story of 29 December 2026, under the Open
 * Government Licence v3.0.
 */
export const SOLAR_PANELS_FOR_THE_NHS: WrittenNews = {
  slug: "solar-panels-for-75-more-health-sites-in-england",
  kind: "NEWS",
  title: "Solar Panels for 75 More Health Sites in England",
  shortSummary:
    "The UK government wants hospitals and other health sites to make their own electricity from sunlight and spend less on energy.",
  categorySlug: "technology",
  difficulty: "A2",
  source: {
    name: "Department for Energy Security and Net Zero",
    url: "https://www.gov.uk/government/news/great-british-energy-solar-panels-cut-bills-for-nhs",
    publishedAt: new Date("2026-12-29T11:51:51Z"),
    licence: "OGL_3_0",
  },
  publishedOnSite: new Date("2026-12-30"),
  paragraphs: [
    {
      english:
        "In 2027, 75 more hospitals and other health sites in England will get solar panels. The UK government announced this on 29 December. Solar panels make electricity from sunlight, so these sites will not need to buy as much energy.",
      turkish:
        "2027'de İngiltere'deki 75 hastane ve sağlık tesisine daha güneş paneli takılacak. Birleşik Krallık hükümeti bunu 29 Aralık'ta duyurdu. Güneş panelleri güneş ışığından elektrik ürettiği için bu tesislerin eskisi kadar çok enerji satın alması gerekmeyecek.",
    },
    {
      english:
        "The sites belong to the NHS, the public health service. The NHS needs a lot of energy, and it costs about £1.2 billion a year. The government says that this bill is 75% higher than in 2019, because fuels like oil and gas became more expensive.",
      turkish:
        "Tesisler, kamu sağlık hizmeti olan NHS'ye ait. NHS'nin çok enerjiye ihtiyacı var ve bunun yıllık maliyeti yaklaşık 1,2 milyar sterlin. Hükümet, petrol ve gaz gibi yakıtlar pahalandığı için bu faturanın 2019'a göre yüzde 75 daha yüksek olduğunu söylüyor.",
    },
    {
      english:
        "The new panels are part of a bigger project. Today, 265 NHS sites already have solar panels. The project has £155 million. This money comes from the government and from Great British Energy, a public energy company.",
      turkish:
        "Yeni paneller daha büyük bir projenin parçası. NHS'nin 265 tesisinde bugün zaten güneş paneli var. Projenin bütçesi 155 milyon sterlin. Bu para hükümetten ve bir kamu enerji şirketi olan Great British Energy'den geliyor.",
    },
    {
      english:
        "Thanks to the project, the NHS could save up to £360 million over 30 years, the government says. It wants the NHS to use this money to care for patients. But the government also says that this number is not certain. It depends, for example, on the price of electricity in the future.",
      turkish:
        "Hükümete göre NHS, bu proje sayesinde 30 yılda 360 milyon sterline kadar tasarruf edebilir. Hükümet, NHS'nin bu parayı hastaların bakımı için kullanmasını istiyor. Ancak bu rakamın kesin olmadığını da belirtiyor. Rakam, örneğin elektriğin gelecekteki fiyatına bağlı.",
    },
    {
      english:
        "Hospitals are not the only places with new panels. Great British Energy has also helped 245 schools in England to get them, and the government wants to reach about 350 schools. Some fire stations and leisure centres, where people do sport, have new panels on their roofs too.",
      turkish:
        "Yeni paneller yalnızca hastanelerde değil. Great British Energy, İngiltere'de 245 okulun da panel taktırmasına yardımcı oldu; hükümet yaklaşık 350 okula ulaşmak istiyor. Bazı itfaiye binalarının ve insanların spor yaptığı merkezlerin çatılarında da yeni paneller var.",
    },
  ],
  senseChoices: {
    2: {
      oil: ["oil-petroleum"],
      public: ["public-adjective"],
      costs: ["cost-verb"],
      about: ["about-approximately"],
      that: ["that-conjunction"],
    },
    3: { public: ["public-adjective"] },
    4: { that: ["that-conjunction"] },
    5: { about: ["about-approximately"], too: ["too-also"] },
  },
  keyVocabulary: [
    { paragraph: 1, word: "sunlight" },
    { paragraph: 1, word: "electricity" },
    { paragraph: 2, word: "expensive" },
    { paragraph: 2, word: "bill" },
    { paragraph: 2, word: "fuels" },
    { paragraph: 4, word: "save" },
    { paragraph: 4, word: "patients" },
    { paragraph: 5, word: "roofs" },
  ],
  expressions: [{ expression: "thanks-to", paragraph: 4, text: "Thanks to" }],
};
