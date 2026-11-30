import os

class TacticalExplainer:
    """Optional IBM watsonx / Granite integration with a deterministic fallback."""

    def __init__(self, api_key=None, project_id=None):
        self.api_key = api_key or os.getenv("IBM_WATSONX_APIKEY")
        self.project_id = project_id or os.getenv("IBM_WATSONX_PROJECT_ID")

    def generate_explanation(self, analysis_result):
        attack = float(analysis_result.get("attacking_dominance", 0))
        defend = float(analysis_result.get("defending_dominance", 0))
        coverage = float(analysis_result.get("total_coverage", 0))

        fallback = self._fallback(attack, defend, coverage)
        if not (self.api_key and self.project_id):
            return fallback + "\n\nبرای فعال‌سازی توضیح مبتنی بر مدل زبانی IBM، کلید دسترسی و شناسه پروژه را در تنظیمات وارد کنید."

        try:
            from ibm_watsonx_ai.foundation_models import ModelInference
            model = ModelInference(
                model_id="ibm/granite-3-8b-instruct",
                credentials={"url": "https://us-south.ml.cloud.ibm.com", "apikey": self.api_key},
                project_id=self.project_id,
            )
            prompt = f"""به زبان فارسی و با لحن تحلیلگر فوتبال، شاخص‌های زیر را تفسیر کن.
این اعداد فقط تخمین هندسی کنترل فضایی در لحظه یک شوت هستند و مالکیت واقعی توپ نیستند.
کنترل تیم مهاجم در یک‌سوم حمله: {attack:.1f} درصد
کنترل تیم مدافع در یک‌سوم حمله: {defend:.1f} درصد
پوشش محاسبه‌شده زمین: {coverage:.1f} درصد
سه نکته تحلیلی، دو محدودیت و دو پیشنهاد برای بررسی مربی ارائه کن. از ادعای قطعی درباره نتیجه مسابقه خودداری کن."""
            response = model.generate_text(prompt=prompt, params={"max_new_tokens": 450, "temperature": 0.25})
            return response if isinstance(response, str) else str(response)
        except Exception as exc:
            return fallback + f"\n\nاتصال به سرویس هوش مصنوعی برقرار نشد؛ گزارش پایه نمایش داده شده است. جزئیات فنی: {exc}"

    @staticmethod
    def _fallback(attack, defend, coverage):
        if attack >= 60:
            interpretation = "تیم مهاجم در یک‌سوم انتهایی سهم بیشتری از کنترل فضایی محاسبه‌شده دارد."
        elif defend >= 60:
            interpretation = "تیم مدافع در یک‌سوم انتهایی سهم بیشتری از کنترل فضایی محاسبه‌شده دارد؛ این وضعیت می‌تواند با فشردگی دفاعی مرتبط باشد."
        else:
            interpretation = "تقسیم کنترل فضایی در یک‌سوم انتهایی نسبتاً متعادل است."
        return (
            "گزارش تاکتیکی پایه\n\n"
            f"• {interpretation}\n"
            f"• سهم محاسبه‌شده مهاجم: {attack:.1f}٪\n"
            f"• سهم محاسبه‌شده مدافع: {defend:.1f}٪\n"
            f"• پوشش محاسبه‌شده زمین: {coverage:.1f}٪\n\n"
            "پیشنهاد برای بررسی کادر فنی:\n"
            "۱. موقعیت بازیکنان نزدیک به محل شوت و فاصله خطوط تیم بررسی شود.\n"
            "۲. این تصویر با چند رویداد دیگر و فیلم مسابقه تطبیق داده شود.\n\n"
            "محدودیت: تقسیم‌بندی ورونوی تنها یک تقریب هندسی بر پایه نزدیک‌ترین بازیکن است و به‌تنهایی نشان‌دهنده مالکیت توپ، کیفیت تصمیم یا برتری تاکتیکی قطعی نیست."
        )
