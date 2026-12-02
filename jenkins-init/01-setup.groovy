import jenkins.model.*
import hudson.security.*
import hudson.slaves.*
import hudson.model.Node

def instance = Jenkins.getInstance()

// Configure admin user if security realm is not yet configured
if (!(instance.getSecurityRealm() instanceof HudsonPrivateSecurityRealm)) {
    def hudsonRealm = new HudsonPrivateSecurityRealm(false)
    hudsonRealm.createAccount("sp23-bcs-018", "SP23-BCS-018@jenkins")
    instance.setSecurityRealm(hudsonRealm)

    def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
    strategy.setAllowAnonymousRead(false)
    instance.setAuthorizationStrategy(strategy)
}

// Mandatory: Built-in executors on Controller must be 0
instance.setNumExecutors(0)
instance.setLabelString("")

// Create permanent inbound Agent node sp23-bcs-018-linux if missing
def agentName = "sp23-bcs-018-linux"
if (instance.getNode(agentName) == null) {
    DumbSlave agent = new DumbSlave(
        agentName,
        "/home/jenkins/agent",
        new JNLPLauncher(true)
    )
    agent.setNodeDescription("Docker Jenkins Agent for SP23-BCS-018 (Hajira Riaz)")
    agent.setNumExecutors(2)
    agent.setMode(Node.Mode.NORMAL)
    agent.setLabelString("sp23-bcs-018-linux")
    agent.setRetentionStrategy(new RetentionStrategy.Always())
    instance.addNode(agent)
}

instance.save()
