// Groups the free-text "from" / "to" answers into one name per area, so "مدينة الشروق", "الشروق",
// "شروق" and "الشررق" all count as الشروق. Rules only (no outside service): the text is
// normalised (alef/ya/ta-marbuta forms, Arabic digits, extra spaces) and matched against a list
// of keywords per area, in order. Anything that matches nothing stays visible as "غير مصنف"
// together with what the person typed, so a keyword can be added here.
window.RoundsPlaces = (() => {
  'use strict';
  const fold = (s) => String(s ?? '')
    .replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d))
    .replace(/[أإآا]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ـ/g, '')
    .replace(/(.)\1+/g, '$1') // "االعصافرة", "الشررق"
    .toLowerCase().replace(/\s+/g, ' ').trim();

  // [area, keywords...]. Order matters: the first area with a matching keyword wins, so more
  // specific places come before broad ones (e.g. "حدائق العاصمه" before "العاصمه").
  const AREAS = [
    ['الشروق', 'شروق', /(^|\s)(ال)?شرق(\s|\d|$)/, 'shorouk', 'sherouk', 'وصال'],
    ['مدينة بدر', 'بدر', 'badr'],
    ['مدينتي', 'مدينتي', 'madinaty'],
    ['الرحاب', 'رحاب', 'rehab'],
    ['حدائق العاصمة', 'حدايق العاصمه', 'حدائق العاصمه', 'مدينه نور', 'نور سيتي', 'noor city'],
    ['العاصمة الإدارية', 'العاصمه', 'capital'],
    ['المستقبل', 'المستقبل', 'مستقبل', 'هايكستب'],
    ['العبور', 'العبور', 'عبور'],
    ['التجمع', 'تجمع', 'district 5', 'ميفيدا', 'مافيدا', 'كايروفيستفال', 'كايرو فيستفال', 'قطاميه', 'بريطانيه', 'بيفيرلي', 'new cairo', 'ياسمين', 'قرنفل', 'قرونفل', 'ميراج', 'مجمع البنوك'],
    ['القرية الذكية', 'القريه الذكيه', 'داندي', 'smart village'],
    ['مدينة نصر', 'نصر', 'رابعه', 'مكرم عبيد', 'عباس العقاد', 'اول عباس', 'حسن مامون', 'الحي العاشر', 'جنينه مول', 'ميدان الساعه', 'nasr', 'الطيران'],
    ['مصر الجديدة', 'مصر الجديده', 'الكوربه', 'شراتون', 'السبع عمارات', 'شيراتون', 'المطار', 'الف مسكن', 'النزهه', 'heliopolis'],
    ['السلام', 'السلام'],
    ['عين شمس والقبة والعباسية', 'عين شمس', 'النعام', 'الاميريه', 'حدائق القبه', 'العباسيه', 'الظاهر'],
    ['المعادي والبساتين', 'معادي', 'معاد', 'العادي', 'البساتين', 'maadi', 'مصر القديمه'],
    ['حلوان و15 مايو', 'حلوان', '15 مايو'],
    ['وسط البلد والزمالك', 'وسط البلد', 'التوفيقيه', 'منيل الروضه', 'باب الشعريه', 'المنيل', 'الجماليه', 'القلعه', 'الزمالك'],
    ['الجيزة', 'جيزه', 'جامعه القاهره', 'الدقي', 'المهندسين', 'فيصل', 'الهرم', 'العمرانيه', 'المريوطيه', 'امبابه', 'كعبيش', 'كعابيش'],
    ['أكتوبر وزايد', 'اكتوبر', 'زايد', 'october'],
    ['شبرا والقليوبية', 'شبرا', 'قليوب', 'بنها', 'العصافره'],
    ['محافظات تانية', 'اسماعيليه', 'اسماعليه', 'السويس', 'العاشر', 'المنصوره', 'كفر', 'قويسنا', 'الشرقيه', 'ابوحماد', 'الضبعه', 'غردقه', 'المتيب'],
    ['القاهرة من غير تحديد', 'القاهر', 'cairo'],
  ].map(([name, ...keys]) => ({ name, keys: keys.map((k) => (k instanceof RegExp ? k : fold(k))) }));

  const UNKNOWN = 'غير مصنف';
  const cache = new Map();
  function area(raw) {
    const f = fold(raw);
    if (!f) return UNKNOWN;
    if (cache.has(f)) return cache.get(f);
    const hit = AREAS.find((a) => a.keys.some((k) => (k instanceof RegExp ? k.test(f) : f.includes(k))));
    const name = hit ? hit.name : UNKNOWN;
    cache.set(f, name);
    return name;
  }
  return { area, UNKNOWN, names: AREAS.map((a) => a.name) };
})();
