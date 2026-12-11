<!-- © 2026 The MITRE Corporation. All Rights Reserved. -->

# Additional Experimental Results

## Additional Frontier Model Baseline Results

Figures [1](#fig-reward) and [2](#fig-score) provide a more granular
view of GPT-5.4's baseline performance across all prompts on the Seeds
dataset. Overall, the Basic prompt consistently performs worse in terms
of both reward and score. However, performance for individual protocols
varies substantially across prompts. For example, Protocol 1 performs
poorly with Basic and EFP, but consistently achieves a reward and score
of 1 with ESG. Conversely, Protocol 2 consistently receives a score of
$-1$ with ESG, while Basic and EFP produce substantially more scores of
1. These results suggest that, beyond aggregate differences in prompt
performance, the effectiveness of a particular prompt can depend on the
protocol being analyzed.

### Figure 1 {#fig-reward}

![](images/rewards_plot.png){width=90% fig-alt="Reward heat map for GPT-5.4 across all prompts on the Seeds dataset."}

**Reward heat map for GPT-5.4 across all prompts on the Seeds dataset.** Each protocol was evaluated 10 times per prompt.
Test indices 0–9 correspond to Basic, 10–19 to ESG, and 20–29 to EFP.

### Figure 2 {#fig-score}

![](images/score_plot.png){width=90% fig-alt="Score heat map for GPT-5.4 across all prompts on the Seeds dataset."}

**Score heat map for GPT-5.4 across all prompts on the Seeds dataset.** Each protocol was evaluated 10 times per prompt.
Test indices 0–9 correspond to Basic, 10–19 to ESG, and 20–29 to EFP.

## Additional GRPO Results

Figures [3](#fig-before-grpo) and [4](#fig-after-grpo) provide a more
granular comparison of Gemma4-E4B-it's per-protocol performance before and
after fine-tuning with GRPO. Across each protocol, GRPO generally
improves performance. In particular, after GRPO fine-tuning, no parsing
errors occur, and the model achieves a reward of 1 on some protocol
instances.

### Figure 3 {#fig-before-grpo}

![](images/before_grpo.png){width=90% fig-alt="Reward heat map for Gemm4-E4B-it before GRPO fine-tuning on the Augmentations evaluation dataset."}

**Reward heat map for Gemm4-E4B-it before GRPO fine-tuning on the Augmentations evaluation dataset.** Each protocol was
evaluated 10 times with ESG.

### Figure 4 {#fig-after-grpo}

![](images/after_grpo.png){width=90% fig-alt="Reward heat map for Gemma4-E4B-it-GRPO after GRPO fine-tuning on the Augmentations evaluation dataset."}

**Reward heat map for Gemma4-E4B-it-GRPO after GRPO fine-tuning on the Augmentations evaluation dataset.** Each protocol
was evaluated 10 times with ESG.
