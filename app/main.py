import argparse
import os
import sys
import json
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
    
    messages=[{"role": "user", "content": args.p}]
    

    while True:
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=[{
            "type": "function",
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                    "type": "string",
                    "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
                }
            }
            }, 
            {
            "type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                "type": "object",
                "required": ["file_path", "content"],
                "properties": {
                    "file_path": {
                    "type": "string",
                    "description": "The path of the file to write to"
                    },
                    "content": {
                    "type": "string",
                    "description": "The content to write to the file"
                    }
                }
                }
            }
            },
            {
            "type": "function",
            "function": {
                "name": "Bash",
                "description": "Execute a shell command",
                "parameters": {
                "type": "object",
                "required": ["command"],
                "properties": {
                    "command": {
                    "type": "string",
                    "description": "The command to execute"
                    }
                }
                }
            }
            }
            ]  
        )

        if not chat.choices or len(chat.choices) == 0:
            raise RuntimeError("no choices in response")
        
        response = chat.choices[0].message
        message_dict = {
            "role": response.role,
            "content": response.content,
        }
        
        messages.append(response)
        if hasattr(response, "tool_calls") and response.tool_calls:
            message_dict["tool_calls"] =[
                {
                "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in response.tool_calls
            ] 
        
        if not message_dict.get("tool_calls"):
            print(response.content)
            break

        # You can use print statements as follows for debugging, they'll be visible when running tests.
        print("Logs from your program will appear here!", file=sys.stderr)

        for ch in response.tool_calls:
            args = json.loads(ch.function.arguments)
            if ch.function.name == "Read":
                with open(args["file_path"], "r") as fileObject:
                    line = fileObject.read()
                content = line
            elif ch.function.name == "Write":
                contentToWrite = args["content"]
                with open(args["file_path"], "w") as fileObject:
                    fileObject.write(contentToWrite)
                content = contentToWrite
            elif ch.function.name == "Bash":
                command = args["command"]
                command = [command]
                subprocess.run(command, stdout=sys.stdout, stderr=sys.stderr)
                content = command

            messages.append(
                {
                "role": "tool",
                "tool_call_id": ch.id,
                "content": content,
                }
            )

                    
    


if __name__ == "__main__":
    main()
