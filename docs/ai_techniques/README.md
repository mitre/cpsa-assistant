---
bibliography: references.bib
---


<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Additional AI Technique Details

This repository provides evaluation workflows:

- [Azure evaluation](../evaluation/azure/README.md) supports single-shot
  and agentic prompting.
- [vLLM evaluation](../evaluation/vllm/README.md) supports single-shot
  prompting.
- [Choose a different provider](../evaluation/README.md) for single-shot
  prompting with OpenAI, Claude, or another OpenAI-compatible endpoint.

GRPO and SFT training implementations are maintained separately. The training
sections below provide background on those techniques; training code is not
included in this repository.

## Agentic Prompting

For the Basic and EFP prompts, we remove the original CPSA analysis from the input and instruct the agent to perform its own analysis. For ESG, the model retains the initial condensed analysis, $a_c$, and structured suggestion format, but must incorporate its proposed suggestion into the protocol before using CPSA to evaluate subsequent iterations. Each task-specific prompt is additionally prepended with agentic instructions describing how to use the CPSA tool and requiring the LLM to re-analyze its proposed modification before returning a final response. The agent is allowed to run CPSA up to three times per protocol and goal pair in order to prevent infinite iteration.

## Reinforcement Learning from Verifiable Rewards

Reinforcement Learning from Verifiable Rewards (RLVR) [@lambert2025tulu3pushingfrontiers] is an approach to improve the performance of LLMs post-training, when it is possible to objectively measure the quality of the responses of an LLM. The original idea is simple: sample $N$ LLM completions (answers to LLM queries), then "verify" the correctness of the response via a deterministic reward function. Finally, update the model to maximize the expected reward. The original RLVR proposal used Proximal Policy Optimization (PPO) [@schulman2017proximalpolicyoptimizationalgorithms], an RL approach that requires optimizing a policy model (i.e., the model trained to generate responses), and a value function (i.e., the *critic*, a secondary function that predicts the expected rewards).

Group Relative Policy Optimization @shao2024deepseekmathpushinglimitsmathematical (GRPO) simplifies the original idea in RLVR by replacing the critic with a statistical baseline computed from the rewards of a group of completions for the same prompt. This eliminates the need to simultaneously train the model and a value function and makes the training architecture simpler. This approach has been shown highly effective for fine-tuning models when deterministic metrics, such as those we describe in [Section Metrics](../metrics/README.md), are easy to compute, and where it is not essential to optimize for tasks with long-horizons @deoliveira2025learningcriticsrevisitinggrpo. For long-horizons tasks, the role of a critic may be important.

## Supervised Fine-Tuning

Another approach that can be used effectively to improve the performance of LLMs for specific tasks is Supervised-Fine Tuning (SFT). This could be implemented by continuing to update the model weights with a custom dataset with examples directly related to the specific task in question. Low-Rank Adaptation (LoRA) @hu2021loralowrankadaptationlarge is a SFT approach that only requires updating a relatively small portion of the model weights. That is, with this approach, the original model weights are frozen and instead, the fine-tuning process involves training relatively smaller rank-decomposition matrices. This approach results in significantly fewer computations.

## References

::: {#refs}
:::
