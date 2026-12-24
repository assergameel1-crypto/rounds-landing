"""Four sample chats, real model: does Hadi write a reminder or stay quiet? Prints only; saves and sends nothing."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import engine
L=("h","سجّل من هنا، وبتاخد دقيقة:\nhttps://rounds-eg.com/?signup=1\n\nأو أسجّلك أنا هنا في المحادثة، نبدأ؟")
C={"father":[("c","انا اوصل بنتي خمس أيام في الأسبوع"),L,("c","خليني أعرض عليها الموضوع أولا"),("h","طبعاً، خد رأيها براحتكم."),("c","شكراً"),("h","العفو 🌷")],
"button only":[("c","أهلاً، شفت فيديو راوندز وعايز أسجّل مشواري"),("h","أهلاً بيك 👋 أنا هادي."),L],
"trip told":[("c","رايحة من بدر للتجمع كل يوم 7 الصبح"),L,("c","اوكي هفتحه")],
"price":[("c","الاشتراك بكام"),("h","لسه ما اتعلنش."),("c","طيب ابعت اللينك"),L]}
for n,h in C.items(): print(n,'=>',engine.make_reminder_llm(engine.read_key(),h,"f" if n=="trip told" else None)())
