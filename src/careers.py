"""Source-informed career goal presets. AI-curated, not a hiring/degree requirement model.

Role descriptions checked against primary employer pages on 2026-12-04.
Preset text becomes ordinary retrieval input; no course scores or model weights change.
"""
CAREER_PRESETS=[
    dict(id='quant-researcher',title='Quant researcher',
        summary='Investigate data, develop statistical models, and test research ideas. Quantitative research also involves substantial programming and collaboration.',
        focus='Probability and uncertainty · statistical/ML modeling · numerical analysis · experiment design',
        goal='I want to study probability, Bayesian inference, statistical learning and numerical methods for fitting predictive models to data. My goal is quantitative research in finance, with rigorous experiment design and out-of-sample evaluation.',
        sources=[dict(title='Jane Street: quantitative research',url='https://www.janestreet.com/quantitative-research/')]),
    dict(id='quant-developer',title='Quant developer',
        summary='Build the research platforms, data workflows, and production software that quantitative teams use. Performance requirements and languages depend on the team.',
        focus='Algorithms · systems · databases/data pipelines · reliable research and production software',
        goal='I want to prepare for quantitative development: implement efficient algorithms, database-backed data processing, concurrent programs, operating systems and networking. I want to build reliable software infrastructure for systematic trading.',
        sources=[dict(title='Citadel: quantitative developer',url='https://www.citadel.com/careers/engineering/quantitative-developer/')]),
    dict(id='forward-deployed-engineer',title='Forward-deployed engineer',
        summary='Work closely with customers to understand their problems, integrate data and software, and deliver useful applications end to end. The role combines engineering with stakeholder collaboration.',
        focus='Client problem framing · data integration · software design/testing · user research and delivery',
        goal='I want to prepare for forward-deployed engineering: understand client needs, turn ambiguous business problems into working software, integrate databases and data pipelines, test systems, and deliver maintainable applications with real users.',
        sources=[dict(title='Palantir: forward-deployed software engineer',url='https://jobs.lever.co/palantir/7ea66860-ae93-4139-9388-b7284cb33f37')]),
]
