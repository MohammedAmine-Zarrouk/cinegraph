import os
from pathlib import Path
from neo4j import GraphDatabase

def main():
    with GraphDatabase.driver(os.getenv('NEO4J_URI','bolt://localhost:7687'), auth=(os.getenv('NEO4J_USER','neo4j'),os.getenv('NEO4J_PASSWORD','cinegraph2026'))) as driver:
        driver.verify_connectivity()
        with driver.session(database='neo4j') as s:
            # The generated script contains no semicolons inside string literals.
            source=Path(__file__).with_name('base.cypher').read_text(encoding='utf-8')
            source='\n'.join(line for line in source.splitlines() if not line.lstrip().startswith('//'))
            for statement in source.split(';'):
                if statement.strip(): s.run(statement).consume()
            print(s.run('MATCH (n) RETURN count(n) AS noeuds').single()['noeuds'], 'nœuds')
            print(s.run('MATCH ()-[r]->() RETURN count(r) AS relations').single()['relations'], 'relations')
if __name__=='__main__': main()
