import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms
from disaster_detector import build_model
import os

# ── Config ────────────────────────────────────────────────────────────
DATA_DIR    = "../data/AIDER"
SAVE_PATH   = "../data/disaster_efficientnet_b4.pth"
EPOCHS      = 20
BATCH_SIZE  = 16
LR          = 0.001
DEVICE      = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ── Transforms ────────────────────────────────────────────────────────
train_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomVerticalFlip(),
    transforms.RandomRotation(20),
    transforms.ColorJitter(
        brightness=0.3,
        contrast=0.3,
        saturation=0.2
    ),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406],
                         [0.229, 0.224, 0.225])
])

val_transform = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406],
                         [0.229, 0.224, 0.225])
])

# ── Load dataset ──────────────────────────────────────────────────────
print("Loading AIDER disaster dataset...")
full_dataset = datasets.ImageFolder(DATA_DIR, transform=train_transform)

train_size = int(0.8 * len(full_dataset))
val_size   = len(full_dataset) - train_size
train_ds, val_ds = random_split(full_dataset, [train_size, val_size])
val_ds.dataset.transform = val_transform

train_loader = DataLoader(
    train_ds, batch_size=BATCH_SIZE,
    shuffle=True, num_workers=0
)
val_loader = DataLoader(
    val_ds, batch_size=BATCH_SIZE,
    shuffle=False, num_workers=0
)

print(f"Train samples : {train_size}")
print(f"Val   samples : {val_size}")
print(f"Device        : {DEVICE}")
print(f"Classes       : {full_dataset.classes}")

# ── Model ─────────────────────────────────────────────────────────────
model     = build_model(num_classes=5).to(DEVICE)
criterion = nn.CrossEntropyLoss()

# Phase 1 — train classifier head only
for param in model.parameters():
    param.requires_grad = False
for param in model.classifier.parameters():
    param.requires_grad = True

optimizer = torch.optim.Adam(model.classifier.parameters(), lr=LR)
scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
    optimizer, T_max=EPOCHS
)

best_val_acc = 0.0

for epoch in range(EPOCHS):

    # Unfreeze all layers at epoch 4
    if epoch == 4:
        print("\nUnfreezing all layers for full fine-tuning...")
        for param in model.parameters():
            param.requires_grad = True
        optimizer = torch.optim.Adam(model.parameters(), lr=LR * 0.1)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
            optimizer, T_max=EPOCHS - 4
        )

    # ── Train ──────────────────────────────────────────────────────────
    model.train()
    train_loss, train_correct, train_total = 0, 0, 0

    for batch_idx, (images, labels) in enumerate(train_loader):
        images, labels = images.to(DEVICE), labels.to(DEVICE)

        optimizer.zero_grad()
        outputs = model(images)
        loss    = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        train_loss    += loss.item()
        _, predicted   = outputs.max(1)
        train_total   += labels.size(0)
        train_correct += predicted.eq(labels).sum().item()

        if batch_idx % 30 == 0:
            print(f"  Epoch {epoch+1}/{EPOCHS} "
                  f"| Batch {batch_idx}/{len(train_loader)} "
                  f"| Loss: {loss.item():.4f}")

    train_acc = 100.0 * train_correct / train_total

    # ── Validate ───────────────────────────────────────────────────────
    model.eval()
    val_correct, val_total = 0, 0

    with torch.no_grad():
        for images, labels in val_loader:
            images, labels = images.to(DEVICE), labels.to(DEVICE)
            outputs        = model(images)
            _, predicted   = outputs.max(1)
            val_total     += labels.size(0)
            val_correct   += predicted.eq(labels).sum().item()

    val_acc = 100.0 * val_correct / val_total
    scheduler.step()

    print(f"\nEpoch {epoch+1}/{EPOCHS} complete")
    print(f"  Train Acc : {train_acc:.2f}%")
    print(f"  Val   Acc : {val_acc:.2f}%")

    if val_acc > best_val_acc:
        best_val_acc = val_acc
        torch.save(model.state_dict(), SAVE_PATH)
        print(f"  ✓ Best model saved ({val_acc:.2f}%)")

print(f"\nTraining complete. Best val accuracy: {best_val_acc:.2f}%")
print(f"Model saved to: {SAVE_PATH}")