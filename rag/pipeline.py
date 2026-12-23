from llm.chat import chat
from retreival.retreiver import retreive
from db.mongodb import add_messages, get_history

def ask(question:str,session_id,organization_id,username):
    chunks = retreive(question,organization_id)

    context = "\n\n".join(
        chunk["text"]
        for chunk in chunks
    )

    history = get_history(
        session_id,
        organization_id,
        username
    )

    answer = chat(
        question=question,
        context=context,
        history=history
    )

    add_messages(
        session_id,
        "user",
        question,
        organization_id,
        username
    )
    
    add_messages(
        session_id,
        "assistant",
        answer,
        organization_id
        ,username
    )

    sources = [
        {
            "text":chunk["text"]
        }
        for chunk in chunks
    ]

    return{
        "answer":answer,
        "sources":sources
    }