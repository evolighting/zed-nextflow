process INTERPOLATED {
    script:
    def message = 'not bash'
    """
    echo ${message}
    """

    stub:
    'touch out.txt'
}

process SINGLE {
    script:
    'echo single'
}

process TRIPLE {
    shell:
    '''
    echo triple
    '''
}

process IMPLICIT {
    "echo implicit"
}

process EXEC {
    exec:
    println 'not bash'
}

agent PROMPT {
    prompt:
    'not bash'
}
