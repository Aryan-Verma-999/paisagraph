import saved from './refund-translations.json'

// Local templates use the amounts supplied by the engine.
const messages = {
 en: ['English','Refund','Received','Outstanding','The records do not explain the delay. Shall I draft a follow-up?','Please share the status and reference for the remaining refund.','Draft ready. Nothing sent.','Please provide the complete bank statement.','Please confirm the order reference.','Please confirm the case number.','Verified total','Fully refunded.'],
 bn: ['বাংলা','ফেরতের পরিমাণ','পাওয়া গেছে','বাকি','বিলম্বের কারণ নথিতে নেই। তাগাদার খসড়া লিখব?','বাকি টাকা ফেরতের বর্তমান অবস্থা ও রেফারেন্স নম্বর জানাবেন।','খসড়া তৈরি। কিছু পাঠানো হয়নি।','সম্পূর্ণ ব্যাংক স্টেটমেন্ট দিন।','অর্ডারের রেফারেন্স নিশ্চিত করুন।','কেস নম্বর নিশ্চিত করুন।','যাচাইকৃত মোট','পুরো টাকা ফেরত পাওয়া গেছে।'],
 gu: ['ગુજરાતી','રિફંડ','મળ્યા','બાકી','વિલંબનું કારણ નોંધેલું નથી. યાદ અપાવવા માટે સંદેશ લખું?','કૃપા કરીને બાકીના રિફંડની સ્થિતિ અને સંદર્ભ નંબર જણાવો.','મુસદ્દો તૈયાર છે. કંઈ મોકલ્યું નથી.','સંપૂર્ણ બેંક સ્ટેટમેન્ટ આપો.','ઓર્ડરનો સંદર્ભ નંબર જણાવો.','કેસ નંબરની ખાતરી કરો.','ચકાસેલ કુલ રકમ','સંપૂર્ણ રિફંડ મળ્યું છે.'],
 kn: ['ಕನ್ನಡ','ಮರುಪಾವತಿ','ಬಂದ ಮೊತ್ತ','ಬಾಕಿ','ವಿಳಂಬದ ಕಾರಣ ದಾಖಲೆಗಳಲ್ಲಿಲ್ಲ. ನೆನಪಿಸಲು ಸಂದೇಶ ಬರೆಯಲೇ?','ದಯವಿಟ್ಟು ಬಾಕಿ ಮರುಪಾವತಿಯ ಸ್ಥಿತಿ ಮತ್ತು ಉಲ್ಲೇಖ ಸಂಖ್ಯೆ ತಿಳಿಸಿ.','ಕರಡು ಸಿದ್ಧವಾಗಿದೆ. ಏನನ್ನೂ ಕಳುಹಿಸಿಲ್ಲ.','ಸಂಪೂರ್ಣ ಬ್ಯಾಂಕ್ ಸ್ಟೇಟ್ಮೆಂಟ್ ನೀಡಿ.','ಆರ್ಡರ್ ಉಲ್ಲೇಖ ಸಂಖ್ಯೆ ದೃಢೀಕರಿಸಿ.','ಪ್ರಕರಣದ ಸಂಖ್ಯೆ ದೃಢೀಕರಿಸಿ.','ದೃಢೀಕೃತ ಒಟ್ಟು','ಪೂರ್ಣ ಮರುಪಾವತಿ ಬಂದಿದೆ.'],
 ml: ['മലയാളം','റീഫണ്ട്','ലഭിച്ചത്','ബാക്കി','വൈകിയതിന്റെ കാരണം രേഖകളിലില്ല. ഓർമ്മപ്പെടുത്തൽ തയ്യാറാക്കട്ടെ?','ബാക്കി റീഫണ്ടിന്റെ നിലയും റഫറൻസ് നമ്പറും അറിയിക്കൂ.','കരട് തയ്യാറാണ്. ഒന്നും അയച്ചിട്ടില്ല.','മുഴുവൻ ബാങ്ക് സ്റ്റേറ്റ്മെന്റും നൽകുക.','ഓർഡർ റഫറൻസ് സ്ഥിരീകരിക്കുക.','കേസ് നമ്പർ സ്ഥിരീകരിക്കുക.','സ്ഥിരീകരിച്ച ആകെ തുക','മുഴുവൻ തുകയും തിരികെ ലഭിച്ചു.'],
 or: ['ଓଡ଼ିଆ','ଫେରସ୍ତ ରାଶି','ମିଳିଛି','ବାକି','ବିଳମ୍ବର କାରଣ ରେକର୍ଡରେ ନାହିଁ। ମନେ ପକାଇବାକୁ ବାର୍ତ୍ତା ଲେଖିବି କି?','ଦୟାକରି ବାକି ଫେରସ୍ତ ରାଶିର ସ୍ଥିତି ଓ ରେଫରେନ୍ସ ନମ୍ବର ଜଣାନ୍ତୁ।','ଚିଠା ପ୍ରସ୍ତୁତ। କିଛି ପଠାଯାଇନି।','ସମ୍ପୂର୍ଣ୍ଣ ବ୍ୟାଙ୍କ ଷ୍ଟେଟମେଣ୍ଟ ଦିଅନ୍ତୁ।','ଅର୍ଡର ରେଫରେନ୍ସ ନିଶ୍ଚିତ କରନ୍ତୁ।','କେସ୍ ନମ୍ବର ନିଶ୍ଚିତ କରନ୍ତୁ।','ଯାଞ୍ଚ ହୋଇଥିବା ମୋଟ','ସମସ୍ତ ଟଙ୍କା ଫେରସ୍ତ ମିଳିଛି।'],
 pa: ['ਪੰਜਾਬੀ','ਰਿਫੰਡ','ਮਿਲੇ','ਬਾਕੀ','ਦੇਰੀ ਦਾ ਕਾਰਨ ਰਿਕਾਰਡ ਵਿੱਚ ਨਹੀਂ ਹੈ। ਯਾਦ ਦਿਵਾਉਣ ਲਈ ਸੁਨੇਹਾ ਲਿਖਾਂ?','ਕਿਰਪਾ ਕਰਕੇ ਬਾਕੀ ਰਿਫੰਡ ਦੀ ਸਥਿਤੀ ਅਤੇ ਹਵਾਲਾ ਨੰਬਰ ਦੱਸੋ।','ਖਰੜਾ ਤਿਆਰ ਹੈ। ਕੁਝ ਨਹੀਂ ਭੇਜਿਆ।','ਪੂਰੀ ਬੈਂਕ ਸਟੇਟਮੈਂਟ ਦਿਓ।','ਆਰਡਰ ਦੇ ਹਵਾਲੇ ਦੀ ਪੁਸ਼ਟੀ ਕਰੋ।','ਕੇਸ ਨੰਬਰ ਦੀ ਪੁਸ਼ਟੀ ਕਰੋ।','ਤਸਦੀਕ ਕੀਤੀ ਕੁੱਲ ਰਕਮ','ਪੂਰਾ ਰਿਫੰਡ ਮਿਲ ਗਿਆ ਹੈ।'],
 ta: ['தமிழ்','திருப்பித் தர வேண்டியது','கிடைத்தது','மீதம்','தாமதத்திற்கான காரணம் பதிவுகளில் இல்லை. நினைவூட்டல் எழுதவா?','மீதித் தொகையின் நிலை மற்றும் குறிப்பு எண்ணைத் தெரிவிக்கவும்.','வரைவு தயார். எதுவும் அனுப்பப்படவில்லை.','முழு வங்கிக் கணக்கு அறிக்கையைத் தரவும்.','ஆர்டர் குறிப்பு எண்ணை உறுதிசெய்யவும்.','வழக்கு எண்ணை உறுதிசெய்யவும்.','உறுதிசெய்த மொத்தம்','முழுத் தொகையும் கிடைத்தது.'],
 te: ['తెలుగు','రిఫండ్','అందినది','బాకీ','ఆలస్యానికి కారణం రికార్డుల్లో లేదు. గుర్తు చేయడానికి సందేశం రాయనా?','దయచేసి మిగిలిన రిఫండ్ స్థితి, రిఫరెన్స్ నంబర్ తెలియజేయండి.','ముసాయిదా సిద్ధం. ఏమీ పంపలేదు.','పూర్తి బ్యాంక్ స్టేట్‌మెంట్ ఇవ్వండి.','ఆర్డర్ రిఫరెన్స్ నిర్ధారించండి.','కేసు నంబర్ నిర్ధారించండి.','ధృవీకరించిన మొత్తం','పూర్తి రిఫండ్ అందింది.']
}

export const languages = {hi:'Hindi', mr:'मराठी', ...Object.fromEntries(
 Object.entries(messages).map(([code, [label]]) => [code, label])
)}

export function displayText(turn, lang) {
 if (!turn || lang === 'hi') return turn
 if (lang === 'mr') return turn.mr || turn
 const [,refund,received,balance,delay,request,ready,statement,match,clarify,total,settled] = messages[lang]
 const local = (answer, draft=null) => ({answer, draft, origin:'Local'})
 if (turn.tool === 'clarify') return local(clarify)
 if (turn.tool === 'list_open_obligations' && turn.summary) {
   const rows = turn.summary.items.filter(row=>row.due).map(row=>row.case+' '+row.value)
   return local([total+' '+turn.summary.value, ...rows].join(' · '))
 }
 if (turn.status === 'AMBIGUOUS') return local(match+' CR-04 · PG-1045 / PG-1046')
 if (turn.due === null) return local(turn.needs_match ? match : statement)
 if (turn.due === 0) return local(settled)
 if (!turn.amounts) return turn
 const example = turn.case==='PG-1042' && turn.amounts.promised==='₹2,499' &&
   turn.amounts.credited==='₹1,500' && turn.due===99900 && turn.value==='₹999'
 const entry = example && saved[lang]?.[turn.draft?'draft':'answer']
 if (entry && (turn.draft || turn.tool==='investigate_refund')) {
   const origin = entry.adjusted ? 'Sarvam Translate · formatting restored' : 'Sarvam Translate · saved example'
   if (turn.draft) return {answer:turn.value+' · '+ready, draft:entry.text, origin}
   return {answer:entry.text, origin}
 }
 const id = turn.case.startsWith('PG-') ? turn.case+' · ' : ''
 const facts = id+refund+' '+turn.amounts.promised+' · '+received+' '+turn.amounts.credited+' · '+balance+' '+turn.value
 if (turn.draft) return local(turn.value+' · '+ready, facts+'\n'+request)
 return local(turn.tool === 'investigate_refund' ? facts+'\n'+delay : facts)
}
