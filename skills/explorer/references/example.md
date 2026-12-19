# Reference report

Match this density and decision style. The subject here is decision models. Do not copy its numbers, product names, or picks onto another topic.

Keep the option list and the findings about the same set. This reference mentions Solar, Mercury, and Luna in the findings after a shorter opening list. In a finished report, name every option you score.

---

I tested 10 decision models on the same endpoint (OpenRouter /decisions): Jev, OpenAI's Decisions API, Perplexity, Cloudflare, Liquid, Upstage, Inception, Together and Kev.

36 text questions (ticket routing, PII, numbers/dates) plus 8 image questions, each asked in two option orders. 864 calls in total.

What I found:
📊 Accuracy is a near tie. Liquid d1 led at 98.6%, with Jev and Solar at 97.2%. Gaps under 3 points are noise at this sample size.
⚡ Latency is almost the same, around 0.75–0.9 s. Solar was the outlier, with a 28 s p95.
💰 Cost per 1,000 calls varied about 13x, from $0.0026 (Mercury) to $0.035 (Solar).
🔁 Jev, Perplexity and Cloudflare Clef never changed an answer when I reordered the options. The small 4B models flipped 11–20% of the time.
🖼️ Luna, Perplexity, Liquid d1 and Mercury scored 100% on my image questions. Several others scored near chance, so I can't say they read images.

The picks are in the image. My short version: for cheap, high-volume routing, Perplexity pplx-decider or Liquid d1. For the most consistent answers, Jev. If images matter, Luna, Perplexity, Liquid d1 or Mercury.
