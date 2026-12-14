# Project 6(b): fine-tune a small open model

This step runs on a free Colab or Hugging Face GPU, not on your laptop, and it is the one part of
the companion code I haven't run end to end. Use the Hugging Face LLM course's fine-tuning chapter
(Level 6 reading list) for the training code, and check the library versions it pins.

1. `python -m p6_finetune.make_dataset` and upload `data/train.jsonl`. Each row is a chat with one
   user turn and one assistant turn, which is the format supervised fine-tuning tools expect.
2. Pick a 1B to 3B instruct model with a license that allows your use. Train with LoRA so it fits a
   free GPU. Hold out `data/test.jsonl`: never train on it.
3. Export to GGUF and load it in Ollama, or serve it however the course shows.
4. Score it with the same script as everything else:
   `python -m p6_finetune.compare http://localhost:11434/api/chat#your-model`
5. Write the table in your repo: rules vs prompted Claude vs your fine-tune, on valid JSON, risk
   accuracy, cost and seconds per item. Then answer the question in the book: was the model needed?
