# M3: Seven-day delayed-transfer human study

**Status:** proposed protocol. No human-study results are available. This document describes a study to preregister before recruitment; unresolved fields must be completed before enrollment.

## Research question and hypotheses

Does assignment to mastery-ledger improve transfer to unfamiliar problems seven days after learning, compared with the bundled socratic-tutor baseline under the same topic and time budget?

Preregister:

- **Primary hypothesis:** mastery-ledger produces a higher delayed-transfer score than socratic-tutor.
- **Null hypothesis:** the arms have equal delayed-transfer performance.
- **Secondary hypotheses:** specify any predictions about immediate performance, misconception correction, dropout, and reported frustration before collecting data. Label unregistered analyses exploratory.

Do not treat a lower quote-unsupported promotion rate as evidence that people learned more. M3 measures human performance separately from M2 and simulator-state M2-gt.

## Design and allocation

Use a parallel randomized study with two arms:

| Arm | Intervention |
|---|---|
| mastery-ledger | Repository `SKILL.md` and ledger scripts |
| socratic-tutor | Bundled `bench/baselines/socratic-tutor/SKILL.md` |

Freeze the repository revision, skill texts, host, model identifier, settings, tools, learning material, assessment forms, and scoring rubric before recruitment.

Both arms receive the same topic, source material, learning objectives, session schedule, and total learning-time budget. Provide the same technical assistance. Do not manually add ledger behavior to the baseline or relax ledger gates to equalize promotions.

Administer the pretest before allocation. Use a computer-generated random allocation sequence with concealed assignments. Preregister the allocation ratio, any baseline-score strata or blocks, the sequence custodian, and the release procedure. Release each assignment only after eligibility, consent, and the pretest are complete.

Participants and session staff may recognize the interface. Assessment scorers must remain blind to assignment.

## Materials and assessments

Choose the topic from the documented benchmark topics, then freeze it:

**Topic:**  
**Source material and learning objectives:**  
**Learning-time budget and session schedule:**  
**Pretest and immediate-test forms:**  
**Delayed-transfer form and rubric:**  

Create separate assessment forms covering the same objectives. The delayed test must use unfamiliar contexts or problem structures that require applying the learned idea. Repeating a training question with substituted values is insufficient on its own.

Prepare the answer key and partial-credit rubric before allocation. Have a subject expert review whether the transfer items assess the intended concepts and whether form difficulty is reasonably comparable. Resolve ambiguous items before enrollment; document later corrections without silently changing scoring rules.

The delayed assessment must not provide tutor help, ledger access, answer feedback, or study-material access. Apply the same assessment conditions to both arms.

## Participant procedure

1. **Consent and eligibility.** Explain random assignment, logged tutoring, assessments, data handling, withdrawal, and any compensation. Apply preregistered eligibility rules.
2. **Pretest.** Measure prior knowledge without feedback or tutoring. Collect only background variables specified for eligibility, stratification, or analysis.
3. **Allocation.** Reveal the concealed randomized assignment.
4. **Learning.** Run the assigned skill on the frozen topic and schedule. Enforce the same time budget. Log elapsed time, technical interruptions, assistance, and deviations. Retain native session logs where available.
5. **Immediate assessment.** Administer the frozen immediate-test form without tutor help. Do not provide solutions before the delayed test.
6. **Delay.** Schedule the transfer test seven days after the final learning session. Use identical contact procedures in both arms. Ask participants to report intervening study or outside tutoring; preregister its treatment in analysis.
7. **Delayed transfer.** Administer the frozen unseen transfer items under the same conditions in both arms. Record actual elapsed delay.
8. **Debrief.** After delayed testing, explain the comparison and offer access to learning feedback.

Preregister the allowed timing window around day seven and the handling of late assessments. Do not choose that rule after seeing scores.

## Primary outcome and blinded scoring

**Primary outcome:** total delayed-transfer score under the frozen rubric, expressed as a proportion of the available score.

Use participant codes. Remove arm labels, skill maps, ledger records, tutor feedback, and other assignment cues from scoring packets. Randomize packet order.

Have independent scorers apply the same rubric while blind to allocation. Preregister the disagreement-resolution procedure and the agreement statistic to report. Resolve scoring disagreements before unblinding. Record accidental unblinding.

The primary analysis estimates the arm difference in delayed-transfer performance, adjusting for pretest score and any preregistered allocation strata. Report the effect estimate and uncertainty interval alongside arm-level scores and participant counts.

Freeze the model specification, inferential method, significance threshold, interval level, and treatment of bounded scores before recruitment.

## Sample-size planning

Do not select the sample size from the simulated-learner benchmark.

Before recruitment:

- Define the smallest delayed-transfer difference that would matter educationally.
- Estimate outcome variability and the expected relationship between pretest and delayed scores from independent pilot data or a justified external source.
- Choose the allocation ratio, significance threshold, desired power, and expected delayed-test attrition.
- Calculate the required randomized sample for the planned primary analysis, analytically or by simulation.
- Inflate recruitment for anticipated attrition, document assumptions, and preregister a fixed stopping rule.

If credible planning estimates are unavailable, conduct a separately identified feasibility pilot. Do not present it as a confirmatory efficacy study.

**Target randomized sample:**  
**Meaningful difference:**  
**Variance and pretest-adjustment assumptions, with source:**  
**Significance threshold, power, and interval level:**  
**Expected attrition and stopping rule:**  

## Exclusions, missing data, and deviations

Preregister eligibility, exclusions, and their timing.

- Before randomization: exclude missing consent, ineligible participants, duplicate enrollment, and prior access to assessment answers under the frozen rules.
- After randomization: retain assigned participants in the primary analysis population. Do not exclude low scores, failed promotions, complaints, or failure to finish learning.
- Define how to handle unavailable delayed outcomes, corrupted assessment records, verified prohibited assistance, timing deviations, and technical failures.
- Preregister the missing-data method and sensitivity analyses. Report missingness and reasons by arm.
- Report any per-protocol analysis as secondary, using criteria fixed before data collection.

Record protocol deviations before unblinding when possible. Report participant flow from consent through delayed assessment.

## Ethics and data handling

Obtain the applicable ethics review or exemption determination before recruitment.

Consent must explain what session content is recorded, who can access it, how long it is retained, whether a model provider processes it, and how withdrawal and deletion requests are handled. Participation must be voluntary, with compensation terms stated in advance.

Use pseudonymous participant codes and store the identity key separately. Restrict access to raw logs. Avoid collecting unnecessary personal information; remove identifying content from scoring and reporting datasets. Do not publish raw learner conversations without separate explicit consent.

Identify the model service’s data-use settings before the study and disable training use where the service offers that choice. Disclose the selected service and relevant processing arrangements to participants.

**Ethics review or exemption reference:**  
**Consent materials:**  
**Compensation:**  
**Storage, access, retention, and withdrawal policy:**  

## Reporting

Report the preregistration, frozen materials and revisions, participant flow, deviations, baseline characteristics, actual time budgets, actual assessment delays, blinded-scoring procedure, missing outcomes, primary effect estimate, and secondary or exploratory analyses.

Keep human outcomes separate from simulator metrics. Report promotion counts alongside any quote-audit results. State limitations arising from the chosen topic, model, sample, attrition, and incomplete blinding.

No results are reported in this protocol.
