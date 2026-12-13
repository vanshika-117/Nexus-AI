from agent import NexusAgent
import tempfile, os
from database import init_db
def main():
    path = tempfile.mktemp(suffix=".db")
    init_db(path)
    a=NexusAgent(path)
    cases=[
      ("The collection dashboard is showing incorrect numbers.","Bug"),
      ("We need AI to improve agent productivity.","Feature"),
      ("The system is not allowing agents to call customers after 7 PM. Please fix this.","Configuration / Operational"),
      ("Customers are not receiving WhatsApp messages.","Bug")
    ]
    for text, expected in cases:
        actual,_,_=a.classify(text,"Not sure")
        assert actual==expected,(text,actual,expected)
    print("Smoke tests passed.")
    os.remove(path)
if __name__=="__main__": main()
