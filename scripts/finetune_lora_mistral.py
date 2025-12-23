# File: finetune_lora_mistral.py
import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from datasets import load_dataset
import os
import json

# Configuration
MODEL_NAME = "mistralai/Mistral-7B-Instruct-v0.3"
OUTPUT_DIR = "./douce_ecoute_lora"
os.makedirs(OUTPUT_DIR, exist_ok=True)

print("🚀 Démarrage du fine-tuning LoRA pour Douce Écoute")

# 1. Charger le modèle en 4-bit pour économiser la mémoire
print("🔍 Chargement du modèle Mistral-7B...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.float16,
    device_map="auto",
    load_in_4bit=True,  # CRITIQUE pour GPU avec 16GB VRAM
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
)

# 2. Configuration LoRA pour Mistral
print("🎛️  Configuration LoRA...")
lora_config = LoraConfig(
    r=16,  # Rank
    lora_alpha=32,
    target_modules=[
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj",
    ],
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM"
)

# Préparer le modèle
model = prepare_model_for_kbit_training(model)
model = get_peft_model(model, lora_config)

# Afficher les paramètres entraînables
trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
total_params = sum(p.numel() for p in model.parameters())
print(f"📊 Paramètres entraînables: {trainable_params:,} ({100 * trainable_params / total_params:.2f}% du total)")

# 3. Charger le tokenizer
print("🔤 Chargement du tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
tokenizer.pad_token = tokenizer.eos_token
tokenizer.padding_side = "right"

# 4. Charger le dataset
print("📚 Chargement du dataset...")
dataset = load_dataset('json', data_files={
    'train': 'data/train.jsonl',
    'validation': 'data/validation.jsonl'
})

print(f"📊 Taille du dataset: {len(dataset['train'])} exemples d'entraînement")

# 5. Tokenization
def tokenize_function(examples):
    return tokenizer(
        examples["text"],
        truncation=True,
        max_length=512,  # Réduire si problèmes de mémoire
        padding="max_length"
    )

print("🔡 Tokenization des données...")
tokenized_dataset = dataset.map(tokenize_function, batched=True)

# 6. Configuration de l'entraînement
training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=3,
    per_device_train_batch_size=2,  # Ajuster selon la mémoire GPU
    per_device_eval_batch_size=2,
    gradient_accumulation_steps=4,
    warmup_steps=100,
    logging_steps=25,
    eval_steps=250,
    save_steps=500,
    evaluation_strategy="steps",
    save_strategy="steps",
    learning_rate=2e-4,
    fp16=True,
    gradient_checkpointing=True,
    optim="paged_adamw_8bit",
    report_to="none",  # Changer à "wandb" pour le monitoring
    run_name="douce-ecoute-lora",
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=False,
    push_to_hub=False,
    ddp_find_unused_parameters=False,
)

# 7. Collateur de données
data_collator = DataCollatorForLanguageModeling(
    tokenizer=tokenizer,
    mlm=False
)

# 8. Créer le Trainer
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_dataset["train"],
    eval_dataset=tokenized_dataset["validation"],
    data_collator=data_collator,
    tokenizer=tokenizer,
)

# 9. Entraînement
print("🔥 Démarrage de l'entraînement...")
trainer.train()

# 10. Sauvegarde
print("💾 Sauvegarde du modèle...")
model.save_pretrained(f"{OUTPUT_DIR}/final")
tokenizer.save_pretrained(f"{OUTPUT_DIR}/final")

# Sauvegarder aussi la configuration
with open(f"{OUTPUT_DIR}/training_config.json", "w") as f:
    json.dump({
        "base_model": MODEL_NAME,
        "lora_config": lora_config.__dict__,
        "training_args": training_args.to_dict()
    }, f, indent=2)

print(f"\n✅ Fine-tuning terminé !")
print(f"📁 Modèle sauvegardé dans: {OUTPUT_DIR}/final")
print(f"📊 Rapport de training disponible dans: {OUTPUT_DIR}")

# 11. Tester le modèle fine-tuné
print("\n🧪 Test du modèle fine-tuné...")
test_prompts = [
    "Je me sens vide et inutile",
    "I can't sleep and think about my death",
    "Quelles associations pour la santé mentale en France ?"
]

for prompt in test_prompts:
    inputs = tokenizer(f"<s>[INST] {prompt} [/INST]", return_tensors="pt").to(model.device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=200,
            temperature=0.7,
            do_sample=True,
            top_p=0.95,
            repetition_penalty=1.1
        )
    
    response = tokenizer.decode(outputs[0], skip_special_tokens=True)
    response = response.split("[/INST]")[-1].strip()
    
    print(f"\nPrompt: {prompt}")
    print(f"Réponse: {response[:150]}...")