INDIA MULTICHAPTER EVALUATION: 100 CASES

50 clear classifications; 20 cross-chapter decisions; 15 incomplete/conflicting descriptions; 10 multi-item/multi-turn (five each); five misleading/unsupported-evidence tests.
50 distinct Indian eight-digit labels across 17 chapters: 09,10,11,12,15,17,18,25,28,29,39,40,73,82,84,85,90.
Questions are synthetic; reference/model answers are authored examples, not actual model outputs or independent expert approvals.

VERIFICATION BOUNDARY
Each code-bearing case links to an official Indian source and tariff entry checked in this turn. 29 distinct labels use the DGCIS 2022 baseline. The other 21 use official standalone chapter sources: rubber is a 2017 publication; the effective edition of the other standalone sources is unconfirmed. NOT a uniformly 2022-verified or current-2026 benchmark. Align sources to your indexed tariff before formal accuracy claims. No binding rulings, independent customs-expert approval, or current duty verification claimed. Behavioral answers are authored evaluation rubrics, not externally verified legal ground truth.

RUN ALL 100 IN COLAB
1. Extract ZIP. Upload India_Multichapter_100.json and Run_Multichapter_100_After_Cell8.py to MyDrive root.
2. Open v3 and run Cells 1-8 (packages, Drive, database, retrieval, working providers). Do not run the old benchmark cells for this suite.
3. Add a new cell after Cell 8:
%run -i /content/drive/MyDrive/Run_Multichapter_100_After_Cell8.py
4. Results save to MyDrive/multichapter_results as detailed and summary JSON.
API calls incur provider charges. The adapter tests the v3 retrieval-plus-LLM path, NOT your full multi-agent graph. To test your actual agent, use run_suite(cases, agent_fn), returning the documented action/items JSON schema.

SCORING
HS4/6/8 exact match only for code-bearing cases. API failures count as incorrect in applicable denominators. Multi-item codes must match invoice lines; extra/missing lines fail case-level exact match. Latency includes retrieval and LLM execution. Action match is separate and is NOT semantic correctness. Explanation quality, citation support and clarification relevance remain PENDING HUMAN REVIEW. A correct code alone does not prove a supported answer. Report corpus coverage and abstention; the agent may correctly abstain when evidence is absent.

V3 SUBSET
India_v3_SingleTurn_73.json can be loaded as INDIA_SUITE in Cell 7 with the Indian eight-digit prompt, but it excludes 27 cases and does not fix v3's failed-request denominator. Prefer the full-suite runner.

LEAKAGE AND GENERALISATION
Do not index questions, answer keys or manifest. Questions_Only.json excludes gold codes and source locators. The runner sends only question, conversation and jurisdiction to the agent, plus independently retrieved evidence. Official tariff documents are legitimate RAG evidence.
The 50 families recur across categories. This is not 100 independent tariff labels, all chapters, or every possible question. Group related families when splitting; multi-item cases bridge families.

VALIDATION
100 unique IDs and question/history combinations; exact category counts; 50 labels; JSON/CSV counts; authored answer for every case; helper syntax; offline scorer tests for correct/wrong codes, API failure, clarification and swapped invoice lines. Tests used synthetic stand-ins only. No real Colab, database, API or agent execution performed.
