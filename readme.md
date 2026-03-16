# aiLLM Tool Setup & Troubleshooting SOP

---

## 1. Overview
This SOP covers the complete setup of the `aiLLM` tool, fixing common issues (chromadb, SSL), and managing shell aliases in `.zshrc` on macOS.

---

## 2. Prerequisites
- macOS with Homebrew installed
- Python 3 installed (`python3 --version`)
- `zsh` as default shell
- Access to `~/WSpace/tools/aiLLM/`

---

## 3. Setting Up aiLLM From Scratch

### Step 1 — Navigate to the tool directory
```bash
cd ~/WSpace/tools/aiLLM
```

### Step 2 — Create a virtual environment
```bash
python3 -m venv venv
```

### Step 3 — Activate the virtual environment
```bash
source venv/bin/activate
```

### Step 4 — Install dependencies
```bash
pip install chromadb

# If requirements.txt exists
pip install -r requirements.txt
```

### Step 5 — Set up the alias in ~/.zshrc
```bash
echo 'alias ai="/Users/vivek.kumar/WSpace/tools/aiLLM/venv/bin/python3 /Users/vivek.kumar/WSpace/tools/aiLLM/ai.py"' >> ~/.zshrc
source ~/.zshrc
```

### Step 6 — Test
```bash
ai index
```

---

## 4. Fixing chromadb / SSL Issues

### Issue 1 — ModuleNotFoundError: No module named 'chromadb'

**Cause:** Wrong Python being used (system Python instead of venv Python)

**Fix:**
```bash
# Verify chromadb is in the venv
/Users/vivek.kumar/WSpace/tools/aiLLM/venv/bin/pip list | grep chroma

# If missing, install it
/Users/vivek.kumar/WSpace/tools/aiLLM/venv/bin/pip install chromadb
```

---

### Issue 2 — externally-managed-environment error

**Cause:** macOS system Python blocks global pip installs

**Fix:** Always use a virtual environment
```bash
cd ~/WSpace/tools/aiLLM
python3 -m venv venv
source venv/bin/activate
pip install chromadb
```

---

### Issue 3 — SSL TLS CA certificate error
```
Could not find a suitable TLS CA certificate bundle,
invalid path: /tmp/nscacert_combined.pem
```

**Cause:** Corporate VPN/proxy (e.g. Zscaler) intercepting SSL

**Fix Option 1 — Disconnect VPN and retry:**
```bash
pip install chromadb
```

**Fix Option 2 — Point pip to system certs:**
```bash
export SSL_CERT_FILE=/etc/ssl/cert.pem
export REQUESTS_CA_BUNDLE=/etc/ssl/cert.pem
pip install chromadb
```

**Fix Option 3 — Export system keychain certs:**
```bash
security find-certificate -a -p /Library/Keychains/System.keychain > /tmp/certs.pem
export SSL_CERT_FILE=/tmp/certs.pem
pip install chromadb
```

---

## 5. Managing Aliases in ~/.zshrc

### View current aliases
```bash
grep "alias" ~/.zshrc
```

### Add a new alias
```bash
echo 'alias ai="/Users/vivek.kumar/WSpace/tools/aiLLM/venv/bin/python3 /Users/vivek.kumar/WSpace/tools/aiLLM/ai.py"' >> ~/.zshrc
source ~/.zshrc
```

### Check for duplicate aliases
```bash
grep "alias ai" ~/.zshrc
```

### Remove a duplicate alias by line number
```bash
# Find line number first
grep -n "alias ai" ~/.zshrc

# Delete the duplicate line (replace 154 with actual line number)
sed -i '' '154d' ~/.zshrc
source ~/.zshrc
```

### Recommended aliases for better CLI experience
```bash
# Add all at once
cat >> ~/.zshrc << 'EOF'

# Modern CLI tools
alias l="eza -la --icons --git"
alias ll="eza -la --icons --git --sort=modified"
alias lt="eza --tree --icons --level=2"
alias cat="bat --style=auto"
alias grep="rg"
alias ai="/Users/vivek.kumar/WSpace/tools/aiLLM/venv/bin/python3 /Users/vivek.kumar/WSpace/tools/aiLLM/ai.py"
EOF

source ~/.zshrc
```

---

## 6. Installing Modern CLI Tools
```bash
brew install eza bat ripgrep
```

| Tool | Replaces | Usage |
|------|----------|-------|
| `eza` | `ls` | `eza -la --icons --git` |
| `bat` | `cat` | `bat --style=auto filename` |
| `ripgrep` | `grep` | `rg "search term"` |

---

## 7. Quick Troubleshooting Checklist

| Issue | Check | Fix |
|-------|-------|-----|
| `ModuleNotFoundError: chromadb` | `grep "alias ai" ~/.zshrc` | Point alias to venv Python |
| Duplicate alias | `grep -n "alias ai" ~/.zshrc` | `sed -i '' '<line>d' ~/.zshrc` |
| SSL cert error | Check VPN status | Disconnect VPN or export certs |
| Alias not updating | `source ~/.zshrc` | Reload shell config |
| Wrong Python used | `which python3` | Use full venv path in alias |

---

## 8. Verify Everything is Working
```bash
# Check alias is correct
grep "alias ai" ~/.zshrc

# Check venv Python has chromadb
/Users/vivek.kumar/WSpace/tools/aiLLM/venv/bin/pip list | grep chroma

# Run the tool
ai index
```
