"""Coder agent for software development tasks."""

from typing import Any, List, Dict
import asyncio
import re

from ..core.agent import BaseAgent, AgentConfig


class CoderAgent(BaseAgent):
    """
    Specialized agent for coding tasks:
    - Code generation
    - Code review
    - Refactoring
    - Debugging
    """
    
    def __init__(
        self,
        name: str = "Coder",
        description: str = "Software development specialist",
        languages: List[str] = None
    ):
        config = AgentConfig(
            name=name,
            description=description,
            capabilities=[
                'coding',
                'code_generation',
                'code_review',
                'refactoring',
                'debugging',
                'documentation'
            ] + [f'lang_{lang}' for lang in (languages or ['python', 'javascript'])],
            max_concurrent_tasks=3,
        )
        super().__init__(config)
        
        self.languages = languages or ['python', 'javascript']
        self.code_cache: Dict[str, str] = {}
    
    def get_capabilities(self) -> List[str]:
        base = super().get_capabilities()
        return base + [f'lang_{lang}' for lang in self.languages]
    
    async def process_task(self, task: dict) -> Any:
        """Process a coding task."""
        task_type = task.get('type', 'generate')
        
        handlers = {
            'generate': self._generate_code,
            'review': self._review_code,
            'refactor': self._refactor_code,
            'debug': self._debug_code,
            'document': self._document_code,
            'analyze': self._analyze_code,
        }
        
        handler = handlers.get(task_type, self._generate_code)
        return await handler(task)
    
    async def _generate_code(self, task: dict) -> dict:
        """Generate code based on requirements."""
        requirements = task.get('requirements', task.get('content', ''))
        language = task.get('language', 'python')
        
        # Simulate code generation (in real implementation, use LLM)
        await asyncio.sleep(0.1)  # Simulate processing
        
        code = self._mock_generate(requirements, language)
        
        return {
            'language': language,
            'code': code,
            'explanation': f"Generated {language} code based on requirements",
            'dependencies': self._extract_dependencies(code, language),
        }
    
    async def _review_code(self, task: dict) -> dict:
        """Review code for issues."""
        code = task.get('code', task.get('content', ''))
        language = task.get('language', 'python')
        
        await asyncio.sleep(0.1)
        
        issues = self._mock_review(code, language)
        
        return {
            'issues': issues,
            'summary': f"Found {len(issues)} issues",
            'suggestions': [i['suggestion'] for i in issues],
        }
    
    async def _refactor_code(self, task: dict) -> dict:
        """Refactor code for better quality."""
        code = task.get('code', task.get('content', ''))
        goals = task.get('goals', ['improve_readability'])
        
        await asyncio.sleep(0.1)
        
        refactored = self._mock_refactor(code, goals)
        
        return {
            'original': code,
            'refactored': refactored,
            'changes_made': goals,
            'improvements': ['Better naming', 'Reduced complexity', 'Added documentation'],
        }
    
    async def _debug_code(self, task: dict) -> dict:
        """Debug code to find and fix errors."""
        code = task.get('code', task.get('content', ''))
        error = task.get('error', 'Unknown error')
        
        await asyncio.sleep(0.1)
        
        fix = self._mock_debug(code, error)
        
        return {
            'error': error,
            'root_cause': "Simulated root cause analysis",
            'fix': fix,
            'prevention': "Add type checking and unit tests",
        }
    
    async def _document_code(self, task: dict) -> dict:
        """Generate documentation for code."""
        code = task.get('code', task.get('content', ''))
        style = task.get('style', 'google')
        
        await asyncio.sleep(0.1)
        
        docs = self._mock_document(code, style)
        
        return {
            'documentation': docs,
            'style': style,
            'examples': self._generate_examples(code),
        }
    
    async def _analyze_code(self, task: dict) -> dict:
        """Analyze code for metrics and patterns."""
        code = task.get('code', task.get('content', ''))
        
        await asyncio.sleep(0.1)
        
        return {
            'complexity': self._calculate_complexity(code),
            'lines_of_code': len(code.split('\n')),
            'functions': self._extract_functions(code),
            'classes': self._extract_classes(code),
            'imports': self._extract_imports(code),
        }
    
    # ==================== Helper Methods ====================
    
    def _mock_generate(self, requirements: str, language: str) -> str:
        """Mock code generation."""
        templates = {
            'python': f'''"""Generated module for: {requirements}"""

def main():
    """Main function."""
    # TODO: Implement {requirements}
    pass

if __name__ == "__main__":
    main()
''',
            'javascript': f'''/**
 * Generated module for: {requirements}
 */

function main() {{
    // TODO: Implement {requirements}
}}

module.exports = {{ main }};
''',
        }
        return templates.get(language, templates['python'])
    
    def _mock_review(self, code: str, language: str) -> List[dict]:
        """Mock code review."""
        issues = []
        
        # Check for TODOs
        if 'TODO' in code:
            issues.append({
                'line': None,
                'type': 'info',
                'message': 'Code contains TODO items',
                'suggestion': 'Address TODOs before merging',
            })
        
        # Check line length
        for i, line in enumerate(code.split('\n'), 1):
            if len(line) > 100:
                issues.append({
                    'line': i,
                    'type': 'style',
                    'message': 'Line too long',
                    'suggestion': 'Break into multiple lines',
                })
        
        return issues
    
    def _mock_refactor(self, code: str, goals: List[str]) -> str:
        """Mock refactoring."""
        # Simple transformations
        refactored = code
        if 'improve_readability' in goals:
            refactored = refactored.replace('x', 'descriptive_name')
        return refactored
    
    def _mock_debug(self, code: str, error: str) -> str:
        """Mock debugging."""
        # Return code with added error handling
        return f'''try:
    {code}
except Exception as e:
    print(f"Error: {{e}}")
    raise
'''
    
    def _mock_document(self, code: str, style: str) -> str:
        """Mock documentation generation."""
        return f'''"""
Module Documentation

This module provides functionality for the implemented features.

Functions:
    - main(): Entry point

Example:
    >>> result = main()
"""
'''
    
    def _extract_dependencies(self, code: str, language: str) -> List[str]:
        """Extract dependencies from code."""
        if language == 'python':
            imports = re.findall(r'^(?:from|import)\s+(\w+)', code, re.MULTILINE)
            return list(set(imports))
        return []
    
    def _extract_functions(self, code: str) -> List[str]:
        """Extract function names from code."""
        return re.findall(r'def\s+(\w+)\s*\(', code)
    
    def _extract_classes(self, code: str) -> List[str]:
        """Extract class names from code."""
        return re.findall(r'class\s+(\w+)', code)
    
    def _extract_imports(self, code: str) -> List[str]:
        """Extract imports from code."""
        return re.findall(r'^(?:from|import)\s+(.+)', code, re.MULTILINE)
    
    def _calculate_complexity(self, code: str) -> dict:
        """Calculate cyclomatic complexity."""
        # Simple approximation
        branches = len(re.findall(r'\b(if|for|while|and|or)\b', code))
        return {
            'cyclomatic': branches + 1,
            'cognitive': branches,
            'rating': 'low' if branches < 5 else 'medium' if branches < 10 else 'high',
        }
    
    def _generate_examples(self, code: str) -> List[str]:
        """Generate usage examples."""
        return [
            '# Basic usage\nresult = main()',
            '# With parameters\nresult = main(param=value)',
        ]
