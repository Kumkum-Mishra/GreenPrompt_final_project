import type { Profile } from "@/types/api";

export const EXAMPLES: { profile: Profile; label: string; prompt: string }[] = [
  {
    profile: "maths",
    label: "Maths",
    prompt:
      "A bakery sells 24 muffins in the morning and three times as many in the afternoon. Each muffin costs $2.50. How much money does the bakery make in one day?",
  },
  {
    profile: "knowledge",
    label: "Multiple choice",
    prompt: "Which of the following gases makes up most of Earth's atmosphere?\nA. Oxygen\nB. Nitrogen\nC. Carbon dioxide\nD. Argon",
  },
  {
    profile: "reading",
    label: "Reading",
    prompt:
      "Read the passage and answer the question.\n\nPassage: The Golden Gate Bridge spans the strait connecting San Francisco Bay to the Pacific Ocean. Construction began in January 1933 and the bridge opened to traffic in May 1937. At the time it was the longest suspension bridge in the world, with a main span of 1,280 metres.\n\nQuestion: In which year did the bridge open to traffic?",
  },
  {
    profile: "code",
    label: "Code",
    prompt: "Write a Python function that returns the n-th Fibonacci number using iteration, not recursion.",
  },
  {
    profile: "open",
    label: "Writing",
    prompt: "Hi there! Could you please write a 300 word blog post about why electric buses are good for cities? Thank you so much!",
  },
  {
    profile: "image",
    label: "Image",
    prompt: "Generate an image of a lighthouse at sunset in a watercolour style.",
  },
];

export const PROFILE_OPTIONS: { value: Profile | "auto"; label: string }[] = [
  { value: "auto", label: "Detect automatically" },
  { value: "maths", label: "Maths (GSM8K)" },
  { value: "knowledge", label: "Knowledge (MMLU)" },
  { value: "reading", label: "Reading (SQuAD)" },
  { value: "code", label: "Code (MBPP)" },
  { value: "open", label: "Open writing (not measured)" },
  { value: "image", label: "Image (not measured)" },
];
