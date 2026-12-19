# Original and CAPEF prompts (examples for the appendix)

Prompts as sent to the target model in the round 1–2 experiments. Token counts are cl100k_base.

## Exp 6 gold-30 `qa1` (qa)

**Original (17 tokens):** Could you please tell me: what is the capital of France? thanks in advance.

**CAPEF (21 tokens):** Tell me: what is the capital of France? Answer directly in one or two sentences. No preamble.

## Exp 6 gold-30 `cls1` (classification)

**Original (14 tokens):** Classify sentiment as positive or negative only: I love this product.

**CAPEF (32 tokens):** Classify sentiment as positive or negative only: I love this product. Respond in at most 60 words. Be direct; no preamble. No fluff.

## Exp 6 gold-30 `math1` (reasoning)

**Original (13 tokens):** Compute 17 times 19 and reply with the number only.

**CAPEF (33 tokens):** Compliment 17 times 19 and reply with the number only. Respond in at most 60 words. Be direct; no preamble. No fluff.

## Exp 6 gold-30 `sum1` (summarization)

**Original (21 tokens):** Summarize in one short sentence: The cat sat on the mat. It was a sunny afternoon.

**CAPEF (19 tokens):** Summary in one short sentence: The cat sat on the mat. It was a sunny afternoon.

## Exp 6 gold-30 `code1` (coding)

**Original (15 tokens):** Write Python function factorial(n) that returns n factorial. No extra text.

**CAPEF (33 tokens):** Write Python function factorial(n) that returns n factorial. No extra text. Return code only; no prose explanation. Keep the solution minimal and focused. No preamble.

## Pilot gsm8k `gsm8k_0000`

**Original (112 tokens):**

```
Carol and Jennifer are sisters from Los Angeles who love collecting signatures from celebrities. During their summer break from school, the sisters spend every afternoon collecting signatures. After five weeks, Carol and Jennifer compare their autograph books, counting up the number of signatures each sister has collected. Carol has 20 signatures in her book, and Jennifer has 44. The sisters have three more weeks of summer vacation, and they decide they want to reach 100 signatures between them by the end of the summer. How many signatures do the sisters need to collect to reach their goal?
```

**CAPEF (140 tokens):**

```
Carol and Jennifer are sisters from Los Angeles who love collecting signatures from celebrities. During their summer break from school, the sisters spend every afternoon collecting signatures. After five weeks, Carol and Jennifer compare their autograph books, counting up the number of signatures each sister has collected. Carol has 20 signatures in her book, and Jennifer has 44. The sisters have three more weeks of summer vacation, and they decide they want to reach 100 signatures between them by the end of the summer. How many signatures do the sisters need to collect to reach their goal? Compare in a short table or at most 5 bullets. Keep the whole answer under 100 words. Focus only on the key differences.
```

## Pilot gsm8k `gsm8k_0001`

**Original (37 tokens):**

```
A team of 4 painters worked on a mansion for 3/8ths of a day every day for 3 weeks. How many hours of work did each painter put in?
```

**CAPEF (55 tokens):**

```
A team of 4 painters worked on a mansion for 3/8ths of a day every day for 3 weeks. How many hours of work did each painter put in? Respond in at most 60 words. Be direct; no preamble. No fluff.
```

## Pilot humaneval `HumanEval/135`

**Original (98 tokens):**

```

def can_arrange(arr):
    """Create a function which returns the largest index of an element which
    is not greater than or equal to the element immediately preceding it. If
    no such element exists then return -1. The given array will not contain
    duplicate values.

    Examples:
    can_arrange([1,2,4,3,5]) = 3
    can_arrange([1,2,3]) = -1
    """

```

**CAPEF (97 tokens):**

```
def can_arrange(arr):
    """Create a function which returns the largest index of an element which
    is not greater than or equal to the element immediately preceding it. If
    no such element exists then return -1. The given array will not contain
    duplicate values.

    Examples:
    can_arrange([1,2,4,3,5]) = 3
    can_arrange([1,2,3]) = -1
    """
```

## Pilot humaneval `HumanEval/115`

**Original (318 tokens):**

```

def max_fill(grid, capacity):
    import math
    """
    You are given a rectangular grid of wells. Each row represents a single well,
    and each 1 in a row represents a single unit of water.
    Each well has a corresponding bucket that can be used to extract water from it, 
    and all buckets have the same capacity.
    Your task is to use the buckets to empty the wells.
    Output the number of times you need to lower the buckets.

    Example 1:
        Input: 
            grid : [[0,0,1,0], [0,1,0,0], [1,1,1,1]]
            bucket_capacity : 1
        Output: 6

    Example 2:
        Input: 
            grid : [[0,0,1,1], [0,0,0,0], [1,1,1,1], [0,1,1,1]]
            bucket_capacity : 2
        Output: 5
    
    Example 3:
        Input: 
            grid : [[0,0,0], [0,0,0]]
            bucket_capacity : 5
        Output: 0

    Constraints:
        * all wells have the same length
        * 1 <= grid.length <= 10^2
        * 1 <= grid[:,1].length <= 10^2
        * grid[i][j] -> 0 | 1
        * 1 <= capacity <= 10
    """

```

**CAPEF (317 tokens):**

```
def max_fill(grid, capacity):
    import math
    """
    You are given a rectangular grid of wells. Each row represents a single well,
    and each 1 in a row represents a single unit of water.
    Each well has a corresponding bucket that can be used to extract water from it, 
    and all buckets have the same capacity.
    Your task is to use the buckets to empty the wells.
    Output the number of times you need to lower the buckets.

    Example 1:
        Input: 
            grid : [[0,0,1,0], [0,1,0,0], [1,1,1,1]]
            bucket_capacity : 1
        Output: 6

    Example 2:
        Input: 
            grid : [[0,0,1,1], [0,0,0,0], [1,1,1,1], [0,1,1,1]]
            bucket_capacity : 2
        Output: 5
    
    Example 3:
        Input: 
            grid : [[0,0,0], [0,0,0]]
            bucket_capacity : 5
        Output: 0

    Constraints:
        * all wells have the same length
        * 1 <= grid.length <= 10^2
        * 1 <= grid[:,1].length <= 10^2
        * grid[i][j] -> 0 | 1
        * 1 <= capacity <= 10
    """
```
