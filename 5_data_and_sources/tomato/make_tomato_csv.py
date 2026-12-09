# Writes the tomato CSVs copied by hand from the Koshi Province Agriculture Diary 2083 page pictures.
# Nepali text = as printed. English text = translation (to be checked). Empty = the book says nothing.
import csv, sys, os

OUT = sys.argv[1]
SRC = "प्रदेश कृषि डायरी २०८३ (कृषि विकास निर्देशनालय, कोशी प्रदेश, विराटनगर)"
TABLE = "गोलभेंडा, भण्टा र खुर्सानी वर्गका बालीमा लाग्ने रोग र कीराहरू"

problems = [
 dict(id="T1", kind="disease", name_ne="डढुवा रोग", name_en="Blight",
  symptoms_ne="पातमा डढेको जस्तो लक्षण देखिन्छ। सुरुमा पानीले भिजेको जस्तो हल्का खैरो हुन्छ र गाढा खैरो वा कालो रङमा परिणत हुन्छ। अनुकुल वातावरणमा त्यस्ता थोप्लाहरूको वृद्धि भई बोटलाई डढाइदिन्छ। ओसिलो अवस्थामा पातको तल्लो सतहमा सेतो ढुसी देखिन्छ र फलमा खैरा काला दागहरू देखा पर्दछन्।",
  symptoms_en="Leaves look scorched. Spots start light brown and water-soaked, then turn dark brown or black. In favourable weather the spots grow and burn the plant. In damp conditions white mould shows on the underside of leaves, and brown-black spots appear on the fruit.",
  cause_en="The book does not name the organism. It says the spots grow in favourable weather and white mould (ढुसी) shows in damp conditions.",
  damage_en="The plant can be burnt; fruit gets brown-black spots.",
  care_ne="रोग लागेको बोट, पुराना बोटहरू र झारपात बटुली जलाउने र खेतबारी सफासुग्घर राख्ने।",
  care_en="Collect and burn sick plants, old plants and weeds, and keep the field clean.",
  biological_ne="", printed_page="221-222", pdf_page="232-233", check_note=""),
 dict(id="T2", kind="disease", name_ne="टोमाटो मोज्याक भाइरस", name_en="Tomato mosaic virus",
  symptoms_ne="साधारण पातको हरियोपन भन्दा बेग्लै हरिया र हल्का हरिया भागहरूमा छिरबिरे लक्षण देखापर्दछ। त्यस्ता पातहरूमा खाल्डा खुल्डी परेको समेत देखिन सक्छ। बोटबेर्नाको वृद्धि राम्रोसँग हुँदैन र फल कम लाग्छ।",
  symptoms_en="Leaves show a patchy pattern of dark green and light green, unlike normal leaf colour. Leaves may also be dented and puckered. The plant does not grow well and gives less fruit.",
  cause_en="A virus (the book's name for the disease). The book's advice: take seed only from healthy plants, and wash hands after touching sick plants.",
  damage_en="Poor growth and less fruit.",
  care_ne="स्वस्थ बोटमा फलेका फलबाट मात्र बीउ छान्ने। रोगी बोट हटाई नष्ट गर्ने। रोगी बोट छोएर हात राम्ररी नधोई स्वस्थ बोटलाई नछुने।",
  care_en="Take seed only from fruit of healthy plants. Remove and destroy sick plants. After touching a sick plant, wash your hands well before touching healthy plants.",
  biological_ne="", printed_page="222", pdf_page="233", check_note="No medicine is given in the book for this disease."),
 dict(id="T3", kind="disease", name_ne="लीफ कर्ल भाइरस (पात घुम्रिने रोग)", name_en="Leaf curl virus",
  symptoms_ne="यो रोग खुर्सानी र गोलभेंडाको लागि महत्त्वपूर्ण छ। रोग लागेको बोटका पातहरू घुम्रिएर माथितिर फर्कन्छ र पातहरू फिका पहेँलो र साना साना हुन्छन्। त्यस्तो रोग लागेको बोटहरूमा कम फुल्ने वा फलै नलाग्ने पनि हुन सक्छ। यसबाहेक पातहरूमा गुजमुजिएको लक्षण पनि देखा पर्दछन्।",
  symptoms_en="Important in chilli and tomato. Leaves of sick plants curl upward and become pale yellow and small. Sick plants may flower less or give no fruit. Leaves may also look crumpled.",
  cause_en="Spread by whitefly (सेतो झिँगा), as printed: यो रोग सेतो झिँगाबाट सर्ने हुनाले.",
  damage_en="Fewer flowers, little or no fruit.",
  care_ne="रोग लागेको बोट देखा पर्नासाथ उखेलेर नष्ट गर्ने",
  care_en="Pull out and destroy sick plants as soon as they appear.",
  biological_ne="एलो स्टीकी ट्र्याप: लाही, सेतो झिंगा, लिफमाइनर (पृष्ठ २५१)। भर्टिसेलियम लेकानी (ढुसीजन्य): सेतो झिंगा, लाही, लिफमाइनर (पृष्ठ २५२)।",
  printed_page="222", pdf_page="233",
  check_note="One chilli-only sentence left out (खुर्सानीमा पातहरू डुंगाको आकारमा घुम्रिन सक्छ।). The sticky trap and Verticillium are from the book's general lists for whitefly (pages 251-252), not from the tomato table; no dose is given."),
 dict(id="T5", kind="disease", name_ne="ओइलाउने रोग", name_en="Wilt",
  symptoms_ne="बोटहरू सर्लक्क ओइलाएको देखिन्छ। त्यस्ता बोटलाई काटेर सफा पानीमा डाँठ डुबायो भने सेतो शांकाणु निस्केर पानीमा घोलिन्छ र धमिलो बन्छ।",
  symptoms_en="Plants wilt suddenly. If you cut the stem of a sick plant and dip it in clean water, white bacterial ooze comes out and makes the water cloudy.",
  cause_en="Bacteria: the book's stem-in-water test shows bacterial ooze (शाकाणु).",
  damage_en="The plant wilts.",
  care_ne="सोलानेसी परिवारको बाहेक अन्य बाली सँग घुम्ती बाली लगाउने। रोग अवरोधक जातहरू लगाउने।",
  care_en="Rotate with crops outside the Solanaceae (tomato) family. Grow resistant varieties.",
  biological_ne="स्युडोमोनास फ्लुरेसेन्स: चना र गोलभेंडाको ओइलाउने रोग (पृष्ठ २५२)।",
  printed_page="223", pdf_page="234",
  check_note="Printed शांकाणु, read as शाकाणु (bacteria). Pseudomonas is from the book's bio-pesticide list (page 252), which names tomato wilt; no dose is given."),
 dict(id="T6", kind="disease", name_ne="जरामा गाँठा पर्ने रोग", name_en="Root knot nematode",
  symptoms_ne="बोट सानो र ख्याउटे भई बढ्न सक्दैन र पातहरू पहेंलिएर झर्न थाल्छ। त्यस्ता बोटको जरामा साना गिर्खाहरू बनेका हुन्छन् जसले गर्दा पछि बोट ओइलाउँछ।",
  symptoms_en="Plants stay small and weak and cannot grow; leaves turn yellow and start to fall. Small knots form on the roots, and later the plant wilts.",
  cause_en="Nematodes (the book's English name).",
  damage_en="Stunted plants, yellow falling leaves, later wilting.",
  care_ne="अन्न बालीसँग घुम्ती बाली अपनाउने। खेतको खनजोत गहिरोसँग गर्ने। मुख्य बालीसँग सूर्यमुखी, सयपत्री जस्ता फूलको बोटहरू रोप्ने। रोगी बोटहरू उचित तरिकाले नष्ट गर्ने।",
  care_en="Rotate with cereal crops (अन्न बाली). Plough the field deep. Plant flowers such as sunflower and marigold with the main crop. Destroy sick plants properly.",
  biological_ne="", printed_page="223", pdf_page="234", check_note="No medicine is given in the book for this problem."),
 dict(id="T8", kind="pest", name_ne="गोलभेंडाको पात खन्ने कीरा", name_en="Tomato leaf miner (Tuta absoluta)",
  symptoms_ne="यसले कलिलो फल बढी नष्ट गर्छ। लार्भाले पात, डाँठ, मुना र फल भित्र छेडेर क्षति गर्दछ। क्षतिग्रस्त पातलाई नियालेर हेर्दा सेतो झिल्ली भित्र लार्भा देख्न सकिन्छ। यो कीराको प्रकोप बढी भएमा पूरै पातहरू जलेर नष्ट भएको देख्न सकिन्छ।",
  symptoms_en="It mostly destroys young fruit. The larvae bore into leaves, stems, shoot tips and fruit. Look closely at a damaged leaf and you can see the larva inside a white papery patch. In heavy attacks whole leaves look burnt and destroyed.",
  cause_en="Larvae of the insect Tuta absoluta (Meyrick).",
  damage_en="Young fruit destroyed; leaves, stems, shoot tips and fruit bored; whole leaves can dry up.",
  care_ne="बत्तिको पासोको रूपमा प्रयोग वा टिएलएम ल्यूर फेरोमन ओटाटी ट्र्याप वा स्टीकी ट्र्यापमा प्रति रोपनी एउटा प्रयोग गर्ने।",
  care_en="Use a light trap, or a TLM-lure pheromone trap (Ota-T trap) or sticky trap, one per ropani.",
  biological_ne="टिएलएम ल्यूर: टमाटरको पात खन्ने टुटा कीरा (पृष्ठ २५२)।",
  printed_page="224", pdf_page="235", check_note="The book prints 'Tomato leaf minor'; the usual name is leaf miner."),
 dict(id="T9", kind="pest", name_ne="गोलभेंडाको फलको गभारो (हेलीकोभर्पा आर्मीजेरा)", name_en="Tomato fruit borer (Helicoverpa armigera)",
  symptoms_ne="", symptoms_en="", cause_en="Larvae of Helicoverpa armigera (as printed).", damage_en="",
  care_ne="हेली ल्यूर (फनेल ट्र्याप) प्रयोग गर्ने।", care_en="Use the Heli lure in a funnel trap.",
  biological_ne="न्युक्लियर पोलीहेड्रोसिस भाइरस (हेली): गोलभेंडाको फल खाने गभारो (पृष्ठ २५२)।",
  printed_page="251-252", pdf_page="262-263",
  check_note="Only in the book's trap and bio-pesticide lists; the book gives no symptoms and no doses for this pest."),
 dict(id="T10", kind="pest", name_ne="सुर्तीको पात खाने लार्भा (Spodoptera litura)", name_en="Tobacco caterpillar (Spodoptera litura)",
  symptoms_ne="", symptoms_en="", cause_en="Larvae of Spodoptera litura (as printed).", damage_en="",
  care_ne="स्पोडो ल्यूर (फनेल ट्र्याप) प्रयोग गर्ने।", care_en="Use the Spodo lure in a funnel trap.",
  biological_ne="न्युक्लियर पोलीहेड्रोसिस भाइरस (स्पोडो): सुर्तीको पात खाने लार्भा (पृष्ठ २५२)।",
  printed_page="251-252", pdf_page="262-263",
  check_note="Only in the book's lure list, which names tomato among the crops; no symptoms and no doses."),
]

# registered = PQPMC 'List of registered pesticides and import data 2081' (registered_pesticides_2081.pdf), pdf pages
meds = [
 dict(problem_id="T1", option="1", medicine_ne="कपर अक्सिक्लोराइड ५०% डब्लु पी + मेन्कोजेव ७५% डब्लु पी (मिलाएर)",
  medicine_en="Copper oxychloride 50% WP + Mancozeb 75% WP (mixed)",
  dose_as_printed="१.५ ग्राम र १.५ ग्राम मिलाई जम्मा ३ ग्राम प्रति लिटर पानीमा",
  amount="1.5 + 1.5 (total 3)", unit="g", per_litres="1",
  when_as_printed="रोग सुरु हुने बेलादेखि; ७–१० दिनको फरकमा ३–४ पटक बोट राम्ररी भिजिने गरी छर्कने",
  registered="yes (both)", list_pages="75; 80-82", who_class="II (copper oxychloride); U (mancozeb)", printed_page="221-222", check_note=""),
 dict(problem_id="T1", option="2", medicine_ne="क्लोरोथालोनिल ७५% डब्ल पी", medicine_en="Chlorothalonil 75% WP",
  dose_as_printed="१.५ ग्राम प्रतिलिटर पानीमा", amount="1.5", unit="g", per_litres="1", when_as_printed="",
  registered="yes", list_pages="74", who_class="U", printed_page="222", check_note="No spray interval printed for this option."),
 dict(problem_id="T1", option="3", medicine_ne="प्रोपिनेव ७० % डब्ल पी", medicine_en="Propineb 70% WP",
  dose_as_printed="३ ग्राम प्रतिलिटर पानीमा", amount="3", unit="g", per_litres="1", when_as_printed="",
  registered="yes", list_pages="84-85", who_class="U", printed_page="222", check_note="No spray interval printed for this option."),
 dict(problem_id="T1", option="4", medicine_ne="डाइमेथोमर्फ ५०% डब्लु पी", medicine_en="Dimethomorph 50% WP",
  dose_as_printed="१.५ ग्राम प्रतिलिटर पानीमा", amount="1.5", unit="g", per_litres="1", when_as_printed="",
  registered="yes", list_pages="76", who_class="III", printed_page="222", check_note="No spray interval printed for this option."),
 dict(problem_id="T1", option="5", medicine_ne="फेनामिडन १०% + म्यानकोजेब ५० % डब्लु जी", medicine_en="Fenamidone 10% + Mancozeb 50% WG",
  dose_as_printed="३ ग्राम प्रतिलिटर पानीमा", amount="3", unit="g", per_litres="1", when_as_printed="",
  registered="yes (1 product, as WDG)", list_pages="76", who_class="", printed_page="222",
  check_note="Only one registered product (SECTIN); its hazard class could not be read from the list. No spray interval printed."),
 dict(problem_id="T1", option="6", medicine_ne="साइमोक्सानील ८% + म्यानकोजेब ६४%", medicine_en="Cymoxanil 8% + Mancozeb 64% (WP)",
  dose_as_printed="२ ग्राम प्रति लिटर पानीमा", amount="2", unit="g", per_litres="1", when_as_printed="",
  registered="yes", list_pages="79-80", who_class="II", printed_page="222",
  check_note="The book prints no formulation for this one; registered products are WP. No spray interval printed."),
 dict(problem_id="T1", option="7", medicine_ne="मेटाल्याक्सील ८% + म्यानकोजेब ६४ % डब्लु. पी.", medicine_en="Metalaxyl 8% + Mancozeb 64% WP",
  dose_as_printed="२ ग्राम प्रति लिटर पानीमा", amount="2", unit="g", per_litres="1", when_as_printed="",
  registered="yes", list_pages="82-84", who_class="II", printed_page="222", check_note="No spray interval printed for this option."),
 dict(problem_id="T3", option="1", medicine_ne="डाईमेथोएट ३०% ई.सी.", medicine_en="Dimethoate 30% EC (against the whitefly that spreads the virus)",
  dose_as_printed="१ मि.लि. प्रति लिटर पानीका दरले", amount="1", unit="ml", per_litres="1", when_as_printed="",
  registered="yes", list_pages="41-42", who_class="II", printed_page="222",
  check_note="Kills the whitefly, not the virus. No spray interval printed."),
 dict(problem_id="T8", option="1", medicine_ne="ब्यासिलस थुरिन्जीनेसीस कुस्टाकी (बीटी) १% डब्लुपी", medicine_en="Bacillus thuringiensis kurstaki (Bt) 1% WP",
  dose_as_printed="१–२ ग्राम प्रति लि. पानीमा", amount="1-2", unit="g", per_litres="1",
  when_as_printed="सानो अवस्थाको लार्भा हुँदा साँझपख छर्कने",
  registered="strength differs", list_pages="111", who_class="III", printed_page="224",
  check_note="Book says 1% WP, but the 2081 registered list has Bt var. kurstaki 0.5% WP only (EKOTRUMP-BT). Do not publish this dose until the strength is confirmed with the Plant Protection office."),
 dict(problem_id="T8", option="2", medicine_ne="क्लोरएन्ट्रानिलिप्रोल १८.५% एससी", medicine_en="Chlorantraniliprole 18.5% SC",
  dose_as_printed="३ मिली प्रति १०लि. पानीमा राखी", amount="3", unit="ml", per_litres="10", when_as_printed="",
  registered="yes", list_pages="30-31", who_class="U", printed_page="224", check_note="No spray interval printed."),
 dict(problem_id="T8", option="3", medicine_ne="स्पिनोसाड ४५% एससी", medicine_en="Spinosad 45% SC",
  dose_as_printed="१ मिलि प्रति ३ लि. पानीमा राखी", amount="1", unit="ml", per_litres="3", when_as_printed="",
  registered="yes", list_pages="60", who_class="III", printed_page="224", check_note="No spray interval printed."),
]

facts = [
 dict(topic="soil_ph", fact_ne="गोलभेंडा: उपयुक्त पि.एच. ५.५–७.०", fact_en="Suitable soil pH for tomato: 5.5-7.0",
  source=SRC + "; the book cites केन्द्रीय कृषि प्रयोगशाला, हरिहरभवन २०८२", printed_page="154", check_note=""),
 dict(topic="storage_ripe", fact_ne="पाकेको टमाटर: तापक्रम ८–१० डि.से., आद्रता ८५–९० %, बरफ बन्ने तापक्रम -०.५ डि.से., भण्डारण अवधि १–३ हप्ता",
  fact_en="Ripe tomato: store at 8-10 °C, humidity 85-90 %, freezes at -0.5 °C, keeps 1-3 weeks", source=SRC, printed_page="179", check_note=""),
 dict(topic="storage_mature_green", fact_ne="गोलभेंडा (छिप्पेको अवस्था): तापक्रम १०–१३ डि.से., आद्रता ९०–९५ %, बरफ बन्ने तापक्रम -०.५ डि.से., भण्डारण अवधि २–५ हप्ता",
  fact_en="Mature (not yet ripe) tomato: store at 10-13 °C, humidity 90-95 %, freezes at -0.5 °C, keeps 2-5 weeks", source=SRC, printed_page="179", check_note=""),
 dict(topic="chemicals_last", fact_ne="अन्य विधिहरूले नियन्त्रण नभएमा उपयुक्त विषादीको सावधानीपूर्वक प्रयोग गर्ने।",
  fact_en="Use a suitable pesticide carefully only when other methods have not worked.", source=SRC, printed_page="251", check_note=""),
 dict(topic="choose_safer_label", fact_ne="विषादीको बट्टामा नीलो र हरियो रङ्गको संकेत भएको विषादी छनौट गरौं।",
  fact_en="Choose pesticides with a blue or green triangle on the packet (less hazardous).",
  source="प्लान्ट क्वारेन्टिन तथा विषादी व्यवस्थापन केन्द्र, नेपालमा प्रतिबन्धित भएका विषादीहरू (poster)", printed_page="", check_note="From the PQPMC banned-pesticides poster, not the diary."),
]

def write(name, rows, extra):
    keys = list(rows[0].keys())
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["crop"] + keys + list(extra.keys()))
        w.writeheader()
        for r in rows:
            w.writerow({"crop": "tomato", **r, **extra})

write("tomato_problems_koshi_diary_2083.csv", problems, {"source": SRC, "book_table": TABLE})
write("tomato_medicines_koshi_diary_2083.csv", meds, {"source": SRC, "banned_in_nepal": "no"})
write("tomato_other_facts_koshi_diary_2083.csv", facts, {})
print(len(problems), "problems,", len(meds), "medicine options,", len(facts), "facts")
