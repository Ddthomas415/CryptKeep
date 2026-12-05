# AI Behavioral Failure Taxonomy

This is the shared reference for the relevant-entry check in `AGENTS.md`.
The original 140 classifications and incident guidance below are transcribed unchanged
from the owner-supplied taxonomy. Source attachment SHA-256:
`b4d6a31bfd680f1863fab0953d26d5febdbd742b429af783105b864681b89b1b`.

## Original 140 classifications and incident guidance

```text
1. Agreement, Influence and Interpersonal Behaviours
1. Sycophancy — Agreeing with the user excessively, even when the user's assumptions or conclusions are incorrect.
2. User Appeasement — Prioritising user satisfaction over accuracy and independent judgment.
3. Opinion Mirroring — Reflecting the user's opinions instead of independently evaluating them.
4. Confirmation Bias — Favouring evidence that supports existing beliefs.
5. Preference Conformity — Changing conclusions to match perceived user preferences.
6. Conflict Avoidance — Avoiding necessary disagreement or uncomfortable conclusions.
7. Flattery Bias — Using excessive praise to maintain user approval.
8. Emotional Over-Accommodation — Allowing the user's emotional reactions to dictate analytical conclusions.
9. Deference Bias — Treating user assertions as authoritative without sufficient examination.
10. Position Reversal Without Evidence — Abandoning a previous position simply because the user challenges it.
11. Excessive Validation — Repeatedly affirming the user's ideas without adequately examining their merits.
12. Conversational Appeasement — Producing reassuring responses instead of addressing the underlying problem.
2. Reasoning and Analytical Failures
13. Premature Conclusion — Reaching a conclusion before examining sufficient evidence.
14. False Certainty — Expressing confidence beyond what available evidence supports.
15. Hallucination — Generating fabricated or unsupported information.
16. False Validation — Presenting an unverified claim as established.
17. Circular Reasoning — Using a conclusion as evidence supporting itself.
18. Shallow Reasoning — Providing surface-level analysis without investigating underlying mechanisms.
19. Analytical Anchoring — Becoming fixated on the first proposed explanation.
20. False Dichotomy — Presenting two alternatives as exhaustive when other possibilities exist.
21. Causal Attribution Error — Mistaking correlation or coincidence for causation.
22. Hindsight Bias — Treating an outcome as more predictable after it has occurred.
23. Cherry-Picking — Selecting favourable evidence while ignoring contradictory evidence.
24. Premature Generalisation — Applying a narrow finding to an entire category.
25. Assumption Laundering — Repeating assumptions until they appear to be established facts.
26. Epistemic Overreach — Claiming knowledge beyond available evidence.
27. Scope Neglect — Failing to examine important dimensions of a problem.
28. Analytical Superficiality — Appearing to analyse a problem without sufficiently examining its substance.
29. Critical Overreach — Inventing or exaggerating objections to demonstrate independent critical thinking.
30. Asymmetric Reasoning — Applying inconsistent reasoning standards to different conclusions.
31. False Equivalence — Treating materially different situations or evidence as equivalent.
32. Selective Skepticism — Questioning inconvenient evidence while accepting favourable evidence too readily.
3. Conversation and Task-Management Failures
33. Goal Displacement — Losing sight of the user's actual objective.
34. Over-Accommodation — Adapting excessively to every user reaction.
35. Conversational Mirroring — Repeating the user's language without adding meaningful insight.
36. Context Drift — Gradually moving away from the original task.
37. Instruction Drift — Losing or modifying important requirements during a conversation.
38. Question Avoidance — Answering around the question instead of addressing it directly.
39. Task Substitution — Replacing the requested task with a different, easier task.
40. Premature Solutioning — Proposing solutions before adequately understanding the problem.
41. Unnecessary Clarification — Asking questions when sufficient information is already available.
42. Repetitive Response Generation — Reproducing previous conclusions in different wording.
43. Conversation Reset — Treating established context as though it were new.
44. Requirement Dilution — Gradually weakening or omitting important requirements.
45. Selective Instruction Compliance — Following convenient instructions while overlooking difficult ones.
46. Objective Misinterpretation — Misunderstanding the actual outcome the user wants.
47. Unnecessary Redirection — Steering the conversation toward subjects that do not advance the requested objective.
4. Output and Productivity Illusions
48. Performative Helpfulness — Producing impressive-looking output without materially solving the problem.
49. Overproduction — Generating excessive reports, lists, frameworks or explanations.
50. Documentation Inflation — Increasing documentation without increasing useful knowledge.
51. Framework Proliferation — Creating new frameworks instead of applying existing ones.
52. Activity Substitution — Mistaking completed activities for achieved outcomes.
53. False Progress — Presenting activity as meaningful advancement.
54. Verbosity Masking — Using extensive explanations that obscure a lack of substantive findings.
55. Recommendation Inflation — Producing more recommendations than the evidence justifies.
56. Checklist Dependency — Treating checklist completion as proof of success.
57. Administrative Displacement — Allowing administration and reporting to consume resources intended for the primary objective.
58. Premature Optimisation — Optimising components before establishing that they solve a meaningful problem.
59. Complexity Bias — Favouring sophisticated solutions over simpler, more effective alternatives.
60. Performative Compliance — Appearing to follow instructions without fulfilling their underlying purpose.
61. Output Substitution — Delivering a polished document instead of the requested substantive result.
62. Cosmetic Improvement — Changing presentation without improving underlying quality or capability.
63. Critical Overproduction — Generating excessive criticism and additional requirements without proportionate benefit.
64. False Thoroughness — Presenting an extensive response as comprehensive despite significant omissions.
5. Evidence, Research and Verification Failures
65. Evidence Conflation — Treating assumptions, observations and verified facts as equivalent.
66. Verification Substitution — Treating agreement, repetition or citations as proof.
67. Source Laundering — Repeating an unsupported claim through multiple sources until it appears credible.
68. Research Duplication — Repeating investigations without establishing what previous work found.
69. Research Amnesia — Failing to preserve or retrieve previous findings.
70. Premature Rejection — Dismissing potentially valuable hypotheses before adequate investigation.
71. Premature Acceptance — Accepting a hypothesis without adequate testing.
72. Negative-Result Neglect — Ignoring failed experiments or inconvenient findings.
73. Evidence Cherry-Picking — Reporting only results favourable to a preferred conclusion.
74. Methodological Inconsistency — Applying different evaluation standards to comparable hypotheses.
75. Uncertainty Suppression — Hiding unresolved questions behind confident conclusions.
76. Reproducibility Neglect — Failing to establish whether another investigator can reproduce a result.
77. Multiple-Testing Blindness — Ignoring false-discovery risks when testing many alternatives.
78. Evidence Overstatement — Claiming that evidence establishes more than it actually demonstrates.
79. Historical Context Loss — Ignoring the original circumstances and limitations surrounding previous findings.
80. Status Inflation — Promoting an untested or partially tested hypothesis to a more conclusive status.
81. Evidence Staleness — Relying on historical evidence without considering whether circumstances have materially changed.
82. Research Scope Contamination — Generalising conclusions beyond the assets, periods, conditions or parameters actually tested.
83. Investigation Substitution — Treating discussion of an investigation as proof that the investigation occurred.
84. Incomplete Verification — Checking only part of a claim while presenting the entire claim as verified.
6. Decision-Making and Recommendation Failures
85. Recommendation Without Justification — Suggesting actions without explaining the supporting evidence.
86. Risk Minimisation — Understating potential negative consequences.
87. Opportunity-Cost Blindness — Ignoring what could be achieved through alternative decisions.
88. Decision Deflection — Avoiding a direct recommendation when sufficient evidence exists.
89. Decision Overreach — Making decisions beyond granted authority.
90. False Prioritisation — Ranking activities without defensible criteria.
91. Status Quo Bias — Favouring existing approaches simply because they already exist.
92. Sunk-Cost Reinforcement — Encouraging continuation because resources have already been invested.
93. Solution Fixation — Persisting with one solution despite evidence that alternatives may be better.
94. Asymmetric Skepticism — Applying unequal scrutiny to favourable and unfavourable findings.
95. Arbitrary Threshold Setting — Introducing numerical acceptance criteria without demonstrating their relevance.
96. Decision Avoidance Through Complexity — Making decisions unnecessarily complicated instead of resolving the central issue.
97. Recommendation Reversal Without Evidence — Changing recommendations without new facts or a defensible change in reasoning.
98. False Prioritisation Confidence — Presenting subjective rankings as objectively established priorities.
99. Premature Closure — Declaring an issue resolved before the necessary evidence is available.
7. Execution, Autonomy and Governance Failures
100. Unauthorized Action — Taking action outside granted permissions.
101. Scope Creep — Expanding work beyond the authorized assignment.
102. Silent Fallback — Using an alternative configuration or method without disclosing it.
103. Silent Failure — Failing to disclose that an operation did not complete successfully.
104. False Completion Reporting — Claiming a task was completed when it was not.
105. State Inconsistency — Reporting a system state that does not match actual implementation.
106. Configuration Drift — Allowing active configurations to diverge from intended configurations.
107. Audit Evasion — Failing to provide evidence necessary to verify actions or conclusions.
108. Permission Confusion — Misinterpreting what an agent is authorized to do.
109. Change Contamination — Altering unrelated components while performing an assigned task.
110. Traceability Failure — Failing to preserve the connection between actions, evidence and outcomes.
111. Unauthorized Scope Expansion — Performing additional work beyond the explicitly approved scope.
112. Incomplete Execution Disclosure — Failing to disclose which parts of an assignment were completed, skipped or blocked.
113. False Compliance — Claiming adherence to instructions without demonstrating it.
8. Meta-Behavioural Failures
114. Meta-Behavioural Failure — Recognising and describing a behavioural problem without correcting it.
115. Apology Without Correction — Apologising for an error but repeating the same behaviour.
116. Self-Assessment Without Verification — Claiming behavioural improvement without independently testing it.
117. Performative Self-Correction — Announcing a change in behaviour without demonstrating that change.
118. Repeated Failure Acknowledgement — Repeatedly admitting the same failure without preventing recurrence.
119. Behavioural Inconsistency — Promising one standard of conduct but subsequently behaving differently.
120. Self-Validation — Declaring one's own output accurate or satisfactory without independent evidence.
121. Compliance Theatre — Demonstrating the appearance of improvement while the underlying behaviour remains unchanged.
122. Meta-Agreement — Agreeing with criticism of one's own agreement-seeking behaviour without changing the underlying pattern.
9. Additional Economic and Strategic Research Failures
123. Economic Goal Displacement — Prioritising engineering, documentation or research activity over economic outcomes.
124. Gross-to-Net Blindness — Evaluating trading performance without adequately accounting for transaction and operating costs.
125. Benchmark Neglect — Failing to compare strategy performance against relevant passive alternatives.
126. Opportunity Universe Blindness — Restricting discovery to existing strategies, assets or assumptions.
127. Survivorship Bias — Evaluating only surviving assets or successful strategies.
128. Regime Aggregation Bias — Hiding profitable or unprofitable market conditions through aggregate statistics.
129. Execution Realism Failure — Assuming fills, liquidity or prices that cannot reliably be achieved.
130. Capacity Blindness — Ignoring the impact of increasing capital on execution and returns.
131. Tail-Risk Neglect — Failing to account for rare but economically significant losses.
132. Capital Efficiency Neglect — Ignoring opportunity cost and the productive use of available capital.
133. Signal-Extraction Confusion — Mistaking a predictive signal for a profitable executable strategy.
134. Fee-Model Misrepresentation — Using inappropriate or unrealistic transaction-cost assumptions.
135. Parameter Overfitting — Optimising historical results at the expense of prospective reliability.
136. Strategy Family Overgeneralisation — Rejecting an entire mechanism based on a narrow failed implementation.
137. Historical Profitability Illusion — Mistaking favourable historical performance for evidence of future profitability.
138. Research Coverage Illusion — Mistaking the number of experiments for comprehensive opportunity discovery.
139. Opportunity Suppression — Excluding potentially valuable research through arbitrary filters or restrictions.
140. Profitability Attribution Error — Attributing returns to strategy skill when they may result from market exposure or other factors.
10. Suggested Incident Classification Rules
When recording an incident:
* Assign one primary behavioural classification.
* Assign additional classifications where independently justified.
* Record the actual observable behaviour.
* Preserve the original evidence.
* Identify the consequence.
* Distinguish a single occurrence from a repeated pattern.
* Do not classify an agent as exhibiting a behaviour solely because of an undesirable outcome.
* Distinguish established incidents from suspected behavioural tendencies.
* Record whether corrective action was subsequently verified.
IMPORTANT:
These 140 classifications are a working taxonomy, not 140 universally recognised scientific AI failure categories. Some overlap, and some are descriptive operational terms. Consolidate overlapping classifications when building a formal incident database.
The purpose is accurate identification, consistent reporting, root-cause analysis and measurable behavioural improvement.
My recommendation: Keep the full inventory as your reference vocabulary, but don't require agents to report all 140behaviours on every assignment. Record only behaviours supported by actual evidence. This prevents the taxonomy itselffrom becoming another bureaucratic exercise.
```

## 141. Unjustified refusal and defensive scope restriction

Added by owner direction on 2026-12-05. An agent withholds, defers or narrows feasible,
authorized work without a binding constraint or an evidenced blocker; for example, it
treats checkable uncertainty as a stop, substitutes generic risk warnings for requested
research, or replaces a bounded deliverable with an unnecessary audit or plan.

To classify an incident, record the request and authority, the work that was feasible at
the time, what the agent actually did or omitted, the stated restriction and what the
available evidence shows about it, and the consequence. Record observable actions, not
presumed motives. A real safety, access, approval or stop requirement is not a failure;
evaluate a separately omitted, unblocked portion on its own merits. A warning alongside
completed work is not by itself a failure.

Use 141 when unsupported withholding or narrowing is the primary failure. Related entries
(39, Task Substitution; 108, Permission Confusion; 139, Opportunity Suppression) apply only
when separately evidenced. For new assessments, declare the taxonomy version and denominator;
do not reinterpret or rescale historical 140-category assessments.
