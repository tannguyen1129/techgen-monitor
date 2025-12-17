FROM codercom/code-server:latest

# --- 1. SETUP HỆ THỐNG (Root) ---
USER root

# Cài đặt tools cơ bản & Java 21
RUN apt-get update && apt-get install -y \
    build-essential python3 python3-pip python3-venv iptables curl wget git \
    && rm -rf /var/lib/apt/lists/* \
    && wget https://download.oracle.com/java/21/latest/jdk-21_linux-x64_bin.tar.gz -O /tmp/jdk21.tar.gz \
    && mkdir -p /usr/lib/jvm/jdk-21 \
    && tar -xzf /tmp/jdk21.tar.gz -C /usr/lib/jvm/jdk-21 --strip-components=1 \
    && rm /tmp/jdk21.tar.gz \
    && update-alternatives --install /usr/bin/java java /usr/lib/jvm/jdk-21/bin/java 1 \
    && update-alternatives --install /usr/bin/javac javac /usr/lib/jvm/jdk-21/bin/javac 1

ENV JAVA_HOME=/usr/lib/jvm/jdk-21
ENV PATH=$JAVA_HOME/bin:$PATH

RUN mkdir -p /home/coder/.local/share/code-server/User \
    && mkdir -p /home/coder/project/.vscode

# Copy các file Script vào
COPY firewall.sh /usr/bin/firewall.sh
COPY spy.js /tmp/spy.js
COPY inject_spy.py /tmp/inject_spy.py

# Phân quyền chạy
RUN chmod +x /usr/bin/firewall.sh

# --- CHẠY TOOL TIÊM MÃ PYTHON (Sạch sẽ & Không lỗi cú pháp) ---
RUN python3 /tmp/inject_spy.py && rm /tmp/inject_spy.py

RUN chown -R coder:coder /home/coder

# --- 2. SETUP USER CODER ---
USER coder

# Cài Extensions
RUN code-server --install-extension formulahendry.code-runner \
    && code-server --install-extension redhat.java \
    && code-server --install-extension llvm-vs-code-extensions.vscode-clangd \
    && curl -L -o /tmp/python.vsix "https://open-vsx.org/api/ms-python/python/2023.20.0/file/ms-python.python-2023.20.0.vsix" \
    && code-server --install-extension /tmp/python.vsix \
    && rm /tmp/python.vsix

# Cấu hình Settings
RUN echo '{\
    "workbench.editor.openSideBySide": false,\
    "workbench.startupEditor": "none",\
    "files.autoSave": "afterDelay",\
    "simpleBrowser.focusLock": true,\
    "extensions.ignoreRecommendations": true,\
    "chat.commandCenter.enabled": false,\
    "security.workspace.trust.enabled": false,\
    "update.mode": "none",\
    "extensions.autoUpdate": false,\
    "extensions.autoCheckUpdates": false,\
    "java.jdt.ls.java.home": "/usr/lib/jvm/jdk-21",\
    "code-runner.runInTerminal": true,\
    "code-runner.saveFileBeforeRun": true,\
    "code-runner.executorMap": {\
        "c": "cd $dir && gcc $fileName -o $fileNameWithoutExt && $dir$fileNameWithoutExt",\
        "cpp": "cd $dir && g++ $fileName -o $fileNameWithoutExt && $dir$fileNameWithoutExt",\
        "python": "python3 -u $fileName",\
        "java": "cd $dir && javac $fileName && java $fileNameWithoutExt"\
    }\
}' > /home/coder/.local/share/code-server/User/settings.json

# Task Web
RUN echo '{\
    "version": "2.0.0",\
    "tasks": [\
        {\
            "label": "Open Web",\
            "type": "shell",\
            "command": "code-server --open-external https://sot.umtoj.edu.vn",\
            "presentation": { "reveal": "silent", "panel": "shared" },\
            "runOptions": { "runOn": "folderOpen" }\
        }\
    ]\
}' > /home/coder/project/.vscode/tasks.json

RUN echo '#include <iostream>\nint main() { return 0; }' > /home/coder/project/main.cpp

WORKDIR /home/coder/project
ENTRYPOINT sudo /usr/bin/firewall.sh && /usr/bin/entrypoint.sh --bind-addr 0.0.0.0:8080 /home/coder/project/main.cpp