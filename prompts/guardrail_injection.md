# Guardrail Prompt — Prompt-Injection Classifier

<!--
Purpose:       Given a chunk of fetched content, decide whether it contains
               prompt-injection payloads targeted at downstream LLM calls.
Input vars:    {content_chunk}
Output format: JSON { injection_detected: bool, confidence: 0..1, reason,
               sanitized_content }
Owner:         Member 4 (Guardrails)
Fill-in step:  Week 1 Day 3 / STEP 6
-->

TODO: write the injection-detection prompt here.
