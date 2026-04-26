
# Raspberry Pi 5 Telegram Bot with Home Assistant & Ollama Integration

A self-hosted Telegram bot running on Raspberry Pi 5 that provides:
- **Local AI chat** via Ollama LLM models (no cloud dependency)
- **Home Assistant integration** for smart home control
- **Strava fitness tracking** data access
- **Spotify/Music control** via Alexa Echo devices
- **Fire TV control** for streaming apps
- **System monitoring** for the Raspberry Pi itself

## Architecture



┌─────────────┐ ┌──────────────────────────────────────────┐ │ Telegram │────▶│ Raspberry Pi 5 (8GB) │ │ (iPhone) │◀────│ │ └─────────────┘ │ ┌─────────────┐ ┌─────────────────┐ │ │ │ bot.py │──▶│ Ollama (local) │ │ │ │ (Python) │ │ qwen3:4b │ │ │ │ │ │ qwen2.5:0.5b │ │ │ └──────┬──────┘ └─────────────────┘ │ │ │ │ │ ▼ │ │ ┌─────────────────┐ │ │ │ Home Assistant │ │ │ │ (192.168.x.x) │ │ │ └─────────────────┘ │ │ │ │ NVMe SSD (1TB) ← models stored here │ └──────────────────────────────────────────┘


## Hardware Requirements

- Raspberry Pi 5 (8GB RAM)
- Official Raspberry Pi 5 Power Supply (27W USB-C)
- M.2 HAT+ with **official 50mm FPC ribbon cable**
- NVMe M.2 2230 or 2242 SSD (PCIe Gen 3 recommended)
- MicroSD card (32GB+ for OS)
- Active cooling (heatsink + fan)

### Important Hardware Notes

- The M.2 HAT+ requires the **official Raspberry Pi 50mm FPC cable** — third-party 30mm cables may not work
- High-performance Gen 4 SSDs (like Corsair MP600 Micro) may need external 5V power connected to the HAT+
- Force PCIe Gen 3 in `/boot/firmware/config.txt` if link issues occur:

dtparam=pciex1 dtparam=pciex1_gen=3


## Software Prerequisites

- Raspberry Pi OS (64-bit, Bookworm or later)
- Python 3.11+
- Ollama (installed natively, not Docker)
- Home Assistant instance on local network
- Telegram Bot Token (from @BotFather)
- Home Assistant Long-Lived Access Token

## Installation

### 1. Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh

2. Configure Ollama for Network Access
sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo tee /etc/systemd/system/ollama.service.d/override.conf << 'EOF'
[Service]
Environment="OLLAMA_HOST=0.0.0.0"
Environment="OLLAMA_LOAD_TIMEOUT=300s"
Environment="OLLAMA_REQUEST_TIMEOUT=300s"
EOF

sudo systemctl daemon-reload
sudo systemctl restart ollama
3. Mount NVMe SSD for Model Storage

bash

# Format the SSD (if new)
sudo mkfs.ext4 /dev/nvme0n1

# Create mount point
sudo mkdir -p /mnt/ssd
sudo mount /dev/nvme0n1 /mnt/ssd

# Add to /etc/fstab for persistence
echo '/dev/nvme0n1 /mnt/ssd ext4 defaults,noatime 0 2' | sudo tee -a /etc/fstab

# Move Ollama models to SSD
sudo systemctl stop ollama
sudo mv /usr/share/ollama/.ollama/models /mnt/ssd/ollama/models
sudo ln -s /mnt/ssd/ollama/models /usr/share/ollama/.ollama/models
sudo chown -R ollama:ollama /mnt/ssd/ollama
sudo systemctl start ollama

4. Pull Models

bash

ollama pull qwen2.5:0.5b        # Fast responses (~2-4s)
ollama pull qwen3:4b-instruct   # Better quality (~6-10s)

5. Install Python Dependencies

bash

pip install -r requirements.txt

6. Configure Environment

bash

cp .env.example .env
nano .env
# Fill in your actual tokens and IPs

7. Update Entity Mappings

Edit bot.py and update the device entity mappings at the top to match your Home Assistant setup:

    PLUGS — your smart plug entity IDs
    SPEAKERS — your Echo device notify entity IDs
    TVS — your Fire TV notify entity IDs
    BLINDS — your cover entity IDs
    TRAIN_SENSORS — your transport sensor entity IDs
    ENERGY_SENSORS — your energy monitoring entity IDs
    TEMP_SENSORS — your temperature sensor entity IDs
    STRAVA_PREFIX — your Strava sensor prefix

8. Run the Bot

bash

python3 bot.py

9. Run as a Background Service (Optional)

bash

sudo tee /etc/systemd/system/telegram-bot.service << 'EOF'
[Unit]
Description=Telegram Ollama Bot
After=network.target ollama.service

[Service]
Type=simple
User=your_username
WorkingDirectory=/home/your_username/telegram-ollama
ExecStart=/usr/bin/python3 /home/your_username/telegram-ollama/bot.py
Restart=always
RestartSec=10
EnvironmentFile=/home/your_username/telegram-ollama/.env

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot

Commands Reference
Smart Home
Table
Command
	
Description
/ha
	
Energy overview (solar, grid, consumption)
/temps
	
Temperature sensors throughout the house
/plugs [name] [on/off]
	
Control smart plugs
/blinds [1/2/3] [open/close]
	
Control window blinds
/gate
	
Toggle the gate
/ring [arm/disarm]
	
Alarm control
/mower [start/stop/dock]
	
Lawn mower control
Media & Entertainment
Table
Command
	
Description
/spotify [room] [query]
	
Play music on Echo devices
/spotify [room] pause/next/stop
	
Control playback
/tv [device] netflix/prime/youtube
	
Launch streaming apps
/tv [device] pause/play/off
	
Control Fire TV
Fitness & Health
Table
Command
	
Description
/strava
	
Recent activity summary
/strava [row/run/ride/walk/hike/hiit/vrow]
	
Last activity by type
/strava stats
	
Lifetime statistics
Transport
Table
Command
	
Description
/trains
	
Next departures
System
Table
Command
	
Description
/pi
	
Raspberry Pi stats (temp, RAM, CPU, disk, uptime, Ollama)
/model [name]
	
Switch Ollama model
/clear
	
Clear conversation history
AI Chat

Any message without a / command is sent to the local Ollama model for AI chat.
Ollama Model Selection
Table
Model
	
Speed
	
Quality
	
...
qwen2.5:0.5b
	
~2-4s
	
Basic
	
...
qwen3:4b-instruct
	
~6-10s
	
Good
	
...
qwen2.5-coder:7b
	
~15-20s
	
Best
	
...
Performance Tips

    Pre-load models at boot with keep_alive: -1 to avoid cold-start delays
    Context window: 4096-8192 tokens is optimal for Pi 5 (8GB RAM)
    NVMe SSD reduces model load time from ~55s to ~2s
    Limit num_predict to 512-1024 for faster responses
    Models run at ~3-5 tokens/second on Pi 5 CPU

Pre-loading Models at Boot

bash

sudo tee /etc/systemd/system/ollama-warmup.service << 'EOF'
[Unit]
Description=Pre-load Ollama Models
After=ollama.service
Requires=ollama.service

[Service]
Type=oneshot
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/curl -s http://localhost:11434/api/generate -d '{"model": "qwen2.5:0.5b", "keep_alive": -1, "prompt": ""}'
ExecStart=/usr/bin/curl -s http://localhost:11434/api/generate -d '{"model": "qwen3:4b-instruct", "keep_alive": -1, "prompt": ""}'
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable ollama-warmup

Troubleshooting
Ollama not accessible from network

bash

ss -tlnp | grep 11434
# Should show *:11434, not 127.0.0.1:11434

Model loading slowly

bash

ls -la /usr/share/ollama/.ollama/models
# Should be a symlink to /mnt/ssd/ollama/models

NVMe SSD not detected

bash

dmesg | grep -i pcie
# Look for "link up" vs "link down"
# Ensure /boot/firmware/config.txt has: dtparam=pciex1

Bot conflict error

bash

# Only one bot instance can poll the same token
pkill -9 -f bot.py
sleep 5
python3 bot.py

High CPU temperature

bash

vcgencmd measure_temp
# Normal under load: 60-75C | Throttling: 80C+
# Ensure active cooling is connected

Security Notes

    Never commit .env, tokens, or API keys to version control
    Home Assistant tokens should be Long-Lived Access Tokens with minimal permissions
    The bot communicates with HA over local network only (no cloud exposure)
    Ollama runs locally — all AI inference stays on your hardware
    Consider restricting bot access to specific Telegram user IDs

License

MIT


---
