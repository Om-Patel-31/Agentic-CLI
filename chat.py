import sys
import ollama

def chat():
    MODEL_NAME = 'codegemma:7b'

    # Initialize conversation history so the AI remembers context forever
    messages = [
        {'role': 'system', 'content': 'You are a helpful assistant.'}
    ]

    print(f"Chat with {MODEL_NAME} has started.")

    while True:
        try:
            user_input = input("You: ")
            if user_input.lower() in ['exit', 'quit']:
                print('Goodbye')
                break

            if not user_input.strip():
                continue

            # Append user message to conversation history
            messages.append({'role': 'user', 'content': user_input})

            print("AI: ", end="", flush=True)

            stream = ollama.chat(
                model = MODEL_NAME,
                messages = messages,
                stream = True
            )

            full_response = ""
            for chunk in stream:
                chunk_content = chunk['message']['content']
                print(chunk_content, end="", flush=True)
                full_response += chunk_content
            print("\n")

            # Append assistant response to conversation history so AI remembers context
            messages.append({'role': 'assistant', 'content': full_response})

        except KeyboardInterrupt:
            print("Session interrupted. Goodbye!")
            sys.exit(0)
        except Exception as e:
            print(f"Error connecting to local Ollama service: {e}")
            print("Make sure Ollama is running in the background.")
            break

if __name__ == "__main__":
    chat()

