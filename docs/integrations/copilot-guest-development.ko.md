# VS Code Copilot과 RPA Sandbox로 Java 예제 실행하기

VS Code 확장 **0.5.46**로 워크스페이스를 설정하고 로컬 파일을 교환할 수 있습니다. Java 예제는 [자체 호스팅 안내](../../vps/README.ko.md)에 따라 별도로 구성한 사설 MCP 게이트웨이 프로필을 사용합니다. 확장의 자동 로컬 연결에서는 게스트 Java 실행이 활성화되지 않습니다.

1. VS Code에서 새 폴더를 **File → Open Folder…**로 엽니다. 빈 창에서는 로컬 MCP가 등록되지 않습니다.
2. 명령 팔레트에서 **RPA Sandbox: How to Use**를 열고, Welcome에서 **Create Python Environment**, **Install Required Python Packages**를 차례대로 누릅니다. [VSIX 빠른 시작](../quick-start-vsix.ko.md)을 참고하세요.
3. 파일 교환만 실습할 때는 VSIX의 관리형 샌드박스와 로컬 stdio를 쓸 수 있습니다. 에이전트별 Java 실행은 같은 사설 프로필에서 `allow_files: true`와 `allow_guest_dev: true`를 모두 설정한 뒤 사용합니다. 기본 이미지에는 JDK가 없으므로 게스트에 설치하고 `/usr/bin/java`를 사용할 수 있는지 확인하세요.
4. 같은 기기의 클라이언트는 루프백 HTTP, 다른 기기는 사설 HTTPS를 사용하세요. [서버 설정](../../vps/README.md#optional-mcp-file-exchange). HTTP Bearer 및 샌드박스 UUID/토큰은 보호된 저장소에서 사용하세요.
5. **MCP: List Servers**와 현재 Copilot 세션의 **Chat: Open Customizations → MCP Servers**를 각각 확인하세요. 에디터에 보인다고 Copilot 도구로 쓸 수 있는 것은 아닙니다. Java를 실행하기 전에 해당 Copilot 세션에서 `rpa_sandbox_files`와 `rpa_sandbox_dev_run`이 모두 보이는지 확인하세요.

## Hello.java 왕복 예제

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

> 내 테스트 샌드박스에서만 작업해 줘. RPA Sandbox 파일 도구로 위 코드를 Hello.java로 올리고, 게스트 Java 도구로 실행해 줘. result.txt를 내려받아 내용이 Hello from RPA Sandbox인지 확인해 줘. 테스트 샌드박스나 도구가 없으면 이유만 알려줘. 호스트 터미널로 대신 실행하지 마.

새 테스트 샌드박스에서만 실행하세요. 업로드, Java 실행의 종료 코드, 다운로드에서 반환된 파일 내용을 확인하세요. Take Over 중에는 새 게스트 실행이 차단되지만 이미 시작된 실행의 중단을 보장하지 않습니다.
