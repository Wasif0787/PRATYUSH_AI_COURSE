from typing import TypedDict
from langgraph.graph import END, StateGraph


class State(TypedDict):
    number: int
    
def double(state:State)->dict:
    boardnum = state['number']  
    newNumber = boardnum * 2
    print("iin douuble")
    print(newNumber)
    return {'number': newNumber}


def finish(state:State)->dict:
    boardnum = state['number']  
    print("in finish")
    print(boardnum)
    return {'number': boardnum}


def decision(state:State)->str:
    boardnum = state['number']  
    if boardnum < 100:
        return 'double'
    else:
        return 'finish'
    
    
builder = StateGraph(State)
builder.add_node('double', double)
builder.add_node('finish', finish)


builder.set_entry_point('double')

builder.add_conditional_edges(
    "double",
    decision,
    {
        'double': 'double',
        'finish': 'finish'
    }
)


builder.add_edge('finish', END)

graph = builder.compile()


if __name__ == "__main__":
    result = graph.invoke({'number': 5})