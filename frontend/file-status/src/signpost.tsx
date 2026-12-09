/**
 * What the app tab says.
 *
 * The File cannot run the dashboard. The Files renderer serves this page inside
 * an iframe sandboxed without `allow-same-origin`, so every request it makes
 * arrives at the API as `Origin: null` and dies at the CORS preflight, and both
 * `sessionStorage` and `localStorage` throw. A login form here would be a form
 * that cannot sign anyone in, so the tab says where the real dashboard runs and
 * why it is not here.
 */

const DASHBOARD_URL = 'https://preview-chat-29dc44b7-7813-4a6d-af4d-ad1d5e294ac3.space-z.ai/app/';

export function AppSignpost() {
  return (
    <div className="fs-signpost" dir="rtl" lang="ar">
      <h2 className="fs-signpost-title">لوحة المؤسس شغالة على السيرفر، مش جوه الملف</h2>
      <p>
        الملف ده ملف ثابت مستضاف، وبيتفتح جوه إطار معمول له sandbox من غير
        <span dir="ltr" className="fs-code"> allow-same-origin</span>. يعني الصفحة دي ملهاش
        أصل (origin) ومخزنه بيتقفل: أي طلب بيخرج منها بيوصل للـAPI باسم
        <span dir="ltr" className="fs-code"> Origin: null</span>، والسيرفر بيرفض الـpreflight
        بـ400، فتسجيل الدخول مش ممكن من هنا، والجلسة مش ممكن تفضل محفوظة بعد أي تحديث للصفحة.
      </p>
      <p>
        عشان كده مفيش شاشة دخول في الملف. اللوحة الحقيقية بالبيانات الحقيقية على السيرفر:
      </p>
      <p className="fs-signpost-link">
        <a href={DASHBOARD_URL} target="_blank" rel="noreferrer">
          {DASHBOARD_URL}
        </a>
      </p>
      <p className="fs-signpost-note">
        والتاب التاني (حالة الشغل) جوه الملف ومش محتاج سيرفر: أرقامه مولّدة من آخر تشغيل
        للاختبارات والهجرات، مش مكتوبة بإيد.
      </p>
    </div>
  );
}
