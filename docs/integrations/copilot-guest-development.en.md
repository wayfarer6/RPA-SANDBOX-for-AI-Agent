# Use VS Code Copilot to run a Java sample in RPA Sandbox

Use VS Code extension **0.5.45** for workspace setup and local file exchange. For the Java example, use a separate private MCP gateway profile from release **v0.5.45**. The extension's automatic local connection does not enable guest Java.

## Prepare the workspace

1. Create an empty test folder and use **File → Open Folder…** in desktop VS Code. Verify you trust the folder. The local MCP provider does not publish a server in an empty VS Code window.
2. From the Command Palette, open **RPA Sandbox: How to Use**. In Welcome, click **Create Python Environment** and then **Install Required Python Packages**. See the [VS Code Quick Start](../quick-start-vsix.en.md).
3. For file exchange, start a managed sandbox and use the existing VSIX local stdio connection. To run Java with per-agent credentials, use a private managed-sandbox profile with both file exchange and guest development enabled (`allow_files: true` and `allow_guest_dev: true` on the same profile). Install a JDK **inside the guest**, with Java available at `/usr/bin/java`; the default image does not include one.
4. Use loopback HTTP if the MCP client runs on the same host, or private HTTPS for a different host. See [the server guide](../../vps/README.md#optional-mcp-file-exchange). Store the HTTP bearer and the sandbox UUID/token in the client's protected storage, not in chat or a shared config file.
5. Check **MCP: List Servers**, then check **Chat: Open Customizations → MCP Servers** in the actual Copilot session. Editor discovery does not prove the session can call a tool. Before running Java, confirm that `rpa_sandbox_files` and `rpa_sandbox_dev_run` are available in that Copilot session.

## Send, run, and retrieve

Use a new test sandbox. The sample writes `result.txt` in the guest exchange folder without overwriting an existing file.

```java
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;

class Hello {
    public static void main(String[] args) throws Exception {
        String output = "Hello from RPA Sandbox" + System.lineSeparator();
        Path exchange = Path.of(System.getProperty("user.home"), "RPA Exchange");
        Files.writeString(exchange.resolve("result.txt"), output, StandardOpenOption.CREATE_NEW);
        System.out.print(output);
    }
}
```

> Work only in my test sandbox. Upload the sample above as Hello.java using RPA Sandbox's files tool. Run it with the guest Java tool, then download result.txt and confirm it contains Hello from RPA Sandbox. If the sandbox or the tools are unavailable, stop and report why. Do not use the host terminal as a fallback.

Verify the upload, the guest process exit code, and the downloaded file contents. **Take Over** blocks new guest runs while the user has control; it does not prove that a process already running was stopped.
