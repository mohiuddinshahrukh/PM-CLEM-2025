# Basic flask server
from flask import Flask, request, jsonify
import cohere
import anthropic
from google import genai
from cohere import ChatConnector, ClassifyExample, CreateConnectorServiceAuth, Tool, \
    ToolParameterDefinitionsValue, ToolResult, UserMessage, ChatbotMessage
app  = Flask(__name__)

@app.route("/get-user/<user_id>")
def get_user(user_id):
    user_data = {
        "user_id":user_id,
        "name":"Shahrukh",
        "email":"mohiuddinshahrukh@gmail.com"
    }
    extra = request.args.get("extra")
    
    if extra:
        user_data["extra"] = extra
        
    return jsonify(user_data), 200

@app.route("/create-user", methods=["POST"])
def create_user():
    data=[]
    if request.method=="POST":
        data = request.get_json()
    print(f"User data: {data}")
    return jsonify(data)

co = cohere.ClientV2("r0821BA72B86YjfIEK03A0xljZO4DSfH38fKYiOW")
@app.route("/cohere")
def  home():
    try:
        # Call Cohere API
        response = co.chat(
            model="command-r-plus",
            messages=[{"role":"user","content":r'''seeker_guess_prompt: |
  You are the Seeker in "Get to the Point".

  The current sentence fragment is: "[CURRENT_SENTENCE_FRAGMENT]"

  Based on this sentence, what is your guess for the Target Word?
  If you guess incorrectly, the sentence will be extended by a Helper to give you more clues.

  Important Instructions for Your Turn:
  1.  **Think carefully**: Internally reason about the clues in the sentence to arrive at your best possible guess for the Target Word.
  2.  **Exact Word Only**: Synonyms are not accepted as correct. You must guess the exact Target Word.
  3.  **Output Format**: Respond with ONLY your single-word guess. For example: apple
  4.  **Be Concise**: You are encouraged to be efficient. Keep your response to the point (just the guess).
  5.  **Follow Rules**: Adhere closely to all game instructions. The game finishes after the target word has been guessed.

  Your guess:'''}]
        )
        
        # Extract the text response
        print(response)
        response_data = {
        "reply": response.message.content[0].text
        }
        # Return as JSON
        return jsonify(response_data)
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500





client = anthropic.Anthropic(
    # defaults to os.environ.get("ANTHROPIC_API_KEY")
    api_key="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",
)

# @app.route('/')
# def home_claude():
#     message = client.messages.create(
#     model="claude-3-7-sonnet-20250219",
#     max_tokens=1024,
#     messages=[
#     {"role": "user", "content": "Hello, Claude"}
#     ]
#     )
#     return message.content


@app.route('/')
def home_google_gemini():

    client = genai.Client(api_key="AIzaSyBXkIazP67gZsh44rtQ7sae14hFyEausvA")

    response = client.models.generate_content(
        model="gemini-2.0-flash", contents=r'''seeker_guess_prompt: |
  You are the Seeker in "Get to the Point".

  The current sentence fragment is: "[CURRENT_SENTENCE_FRAGMENT]"

  Based on this sentence, what is your guess for the Target Word?
  If you guess incorrectly, the sentence will be extended by a Helper to give you more clues.

  Important Instructions for Your Turn:
  1.  **Think carefully**: Internally reason about the clues in the sentence to arrive at your best possible guess for the Target Word.
  2.  **Exact Word Only**: Synonyms are not accepted as correct. You must guess the exact Target Word.
  3.  **Output Format**: Respond with ONLY your single-word guess. For example: apple
  4.  **Be Concise**: You are encouraged to be efficient. Keep your response to the point (just the guess).
  5.  **Follow Rules**: Adhere closely to all game instructions. The game finishes after the target word has been guessed.

  Your guess:'''
    )
    print(response.text)
    return response.text

if __name__ == "__main__":
    app.run(debug=True)
